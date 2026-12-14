"""Tabular report output (plain-text grid, Markdown or CSV)."""
import csv
import io
import os
import re
from dataclasses import dataclass, field
from math import isnan


def format_cell(value):
    """Format one cell for display: tidy numbers, dashes for missing values."""
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if isnan(value):
            return "nan"
        if value != 0 and abs(value) < 1e-4:
            return f"{value:.2e}"
        return f"{value:,.2f}" if abs(value) >= 1000 else f"{value:.4f}"
    return str(value)


def format_p(p):
    """Format a p-value so tiny values read '<0.0001' instead of '0.0000'."""
    if p is None:
        return "n/a"
    return "<0.0001" if p < 1e-4 else f"{p:.4f}"


_NUMERIC = re.compile(r"^[<>+\-−]?[\d,]*\.?\d+(e[+-]?\d+)?%?$|^[-—]$|^nan$", re.I)


@dataclass
class Table:
    """A titled table with headers, rows and an optional interpretation note."""
    title: str
    headers: list
    rows: list
    note: str = ""

    def _cells(self):
        """Return the formatted cell grid."""
        return [[format_cell(c) for c in row] for row in self.rows]

    def _aligns(self, grid):
        """Right-align numeric columns, left-align the rest."""
        out = []
        for j in range(len(self.headers)):
            col = [r[j] for r in grid]
            out.append("r" if col and all(_NUMERIC.match(c.strip()) for c in col) else "l")
        return out

    def to_text(self, style="grid"):
        """Render as an ASCII grid (style='grid') or a Markdown table ('markdown')."""
        grid = self._cells()
        heads = [str(h) for h in self.headers]
        aligns = self._aligns(grid)
        if style == "markdown":
            grid = [[cell.replace("|", r"\|").replace("\n", "<br>") for cell in row] for row in grid]
            heads = [h.replace("|", r"\|") for h in heads]
        widths = [max([len(h)] + [len(r[j]) for r in grid]) for j, h in enumerate(heads)]
        fit = lambda text, j: text.rjust(widths[j]) if aligns[j] == "r" else text.ljust(widths[j])
        line = lambda cells: "| " + " | ".join(fit(c, j) for j, c in enumerate(cells)) + " |"
        if style == "markdown":
            sep = "| " + " | ".join(("-" * (widths[j] - 1) + ":") if aligns[j] == "r"
                                    else "-" * widths[j] for j in range(len(heads))) + " |"
            body = [line(heads), sep] + [line(r) for r in grid]
        else:
            rule = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
            body = [rule, line(heads), rule] + [line(r) for r in grid] + [rule]
            if not grid:
                body.insert(3, "| " + "(none)".ljust(sum(widths) + 3 * (len(widths) - 1)) + " |")
        return "\n".join(body)

    def to_csv(self):
        """Return the raw (unformatted) table as CSV text."""
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(self.headers)
        writer.writerows(self.rows)
        return buffer.getvalue()


@dataclass
class Report:
    """A titled collection of tables with a short description block."""
    title: str
    meta: list = field(default_factory=list)
    tables: list = field(default_factory=list)

    highlights: list = field(default_factory=list)

    def summary(self):
        """Return a compact plain-text overview without rendering the tables."""
        return "\n".join([self.title, *self.meta, "", *self.highlights]).strip()

    def add(self, *tables):
        """Append one or more tables."""
        self.tables.extend(tables)
        return self

    def render(self, style="grid"):
        """Return the whole report as text."""
        bar = "=" * 78
        md = style == "markdown"
        out = [f"# {self.title}", ""] if md else [bar, f" {self.title.upper()}", bar]
        out += [(f"- {m}" if md else f" {m}") for m in self.meta] + [""]
        for number, table in enumerate(self.tables, 1):
            out.append(f"## {number}. {table.title}" if md else f"[{number}] {table.title}")
            out += ["", table.to_text(style)] if md else [table.to_text(style)]
            if table.note:
                out.append(f"\n*{table.note}*" if md else f"Note: {table.note}")
            out.append("")
        return "\n".join(out)

    def __str__(self):
        """Render with the default grid style."""
        return self.render()

    def save(self, path, style=None):
        """Write the report; '.md' files use Markdown, anything else the grid style."""
        style = style or ("markdown" if str(path).lower().endswith(".md") else "grid")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(self.render(style))

    def save_csv(self, directory):
        """Write each table to its own numbered CSV file and return the paths."""
        os.makedirs(directory, exist_ok=True)
        paths = []
        for number, table in enumerate(self.tables, 1):
            slug = re.sub(r"[^a-z0-9]+", "_", table.title.lower()).strip("_")[:50]
            path = os.path.join(directory, f"{number:02d}_{slug}.csv")
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(table.to_csv())
            paths.append(path)
        return paths

    def save_html(self, path, series):
        """Save an offline chart and expandable tables for the analyzed series."""
        from .visualization import render_html
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(render_html(self, series))

    def save_charts(self, directory, series):
        """Export scalable history and optional reserved-test charts and return paths."""
        from .visualization import chart_files
        os.makedirs(directory, exist_ok=True)
        paths = []
        for name, svg in chart_files(self, series):
            path = os.path.join(directory, name)
            with open(path, "w", encoding="utf-8") as stream:
                stream.write(svg)
            paths.append(path)
        return paths
