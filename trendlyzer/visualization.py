"""Portable reports built with the Python standard library."""
import csv
from html import escape
from pathlib import Path


def cell(value):
    """Round only the displayed results."""
    if value is None:
        return "N/A"
    return f"{value:,.3f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def chart(series, aligned):
    """Plot small multiples with a shared scale and the original in gray."""
    low, high = min(series), max(series)
    span = high-low or 1
    height = 184 * len(aligned) + 40
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 {height}" '
           'font-family="Arial,sans-serif" font-size="15" fill="#34495c">',
           '<title>Original observations in gray against each smoother in color</title>',
           '<rect width="100%" height="100%" fill="white"/>']

    def x(i):
        return 78 + 875*i/(len(series)-1)

    for j, (name, smooth) in enumerate(aligned.items()):
        color = ("#006f69", "#965125", "#5452a3")[j % 3]
        top = j*184 + 42
        svg.append(f'<text x="78" y="{top-16}" font-weight="bold" fill="{color}">{escape(name)}</text>')
        for fraction in (0, 0.5, 1):
            y = top + 128*fraction
            label = cell(high-span*fraction)
            svg.append(f'<path d="M78 {y}h875" stroke="#dae4e9"/>'
                       f'<text x="68" y="{y+5}" text-anchor="end">{label}</text>')
        for line, ink, width in [(series, "#a5b4be", 2), (smooth, color, 2.6)]:
            points = " ".join(f"{x(i):.2f},{top+128*(high-v)/span:.2f}"
                              for i, v in enumerate(line, len(series)-len(line)))
            svg.append(f'<polyline points="{points}" fill="none" stroke="{ink}" '
                       f'stroke-width="{width}" stroke-linejoin="round"/>')
    for i, anchor in [(0, "start"), (len(series)-1, "end")]:
        svg.append(f'<text x="{x(i)}" y="{height-15}" text-anchor="{anchor}">'
                   f'{escape(series.label(i))}</text>')
    return "".join(svg) + "</svg>"


def save_chart(path, series, aligned):
    """Save a chart without requiring a browser or plotting package."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(chart(series, aligned), encoding="utf-8")
    return path


def _tables(data, rows, shared):
    """Generate the same five tables for both file formats."""
    yield ("Statistics", ["Measure", "Value"], list(data["Statistics"].items()),
           "Sample variance and standard deviation use n − 1. Shape uses population moments.")
    patterns = {**data["Trend"], **data["Patterns"]}
    yield ("Patterns", ["Measure", "Result"], list(patterns.items()),
           "Slope is change per time unit. Seasonal strength ranges from 0 to 1. Longer cycles are exploratory.")
    yield ("Stationarity", ["Series", "Count", "Lags", "ADF statistic", "Decision at 5%"],
           [[name, *result] for name, result in data["Stationarity"].items()],
           "The ADF test rejects a unit root below −2.86. Failure to reject leaves the question open.")
    flags = data["Anomalies"]
    yield ("Anomalies", ["Time", "Reading", "Modified z"], flags["Points"],
           (flags["Reason"] or f'{flags["Flags"]} flagged') +
           ". Scores above 3.5 in absolute value are flagged after removing trend and seasonality. Endpoints lack a centered average.")
    yield ("Comparison", list(rows[0]), [list(row.values()) for row in rows],
           f"All methods use {len(shared)} shared dates from {shared.label(0)} to {shared.label(-1)}. "
           "Fewer flags alone do not establish better performance.")


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#eef3f4;color:#17334a;font:16px/1.5 Arial,sans-serif}
main{margin:auto;max-width:1100px;padding:4% 3%}header{background:#123447;color:white;padding:4%}
h1{line-height:1.15;font-size:clamp(26px,4vw,42px);margin:14px 0}
small{color:#99e2d6;letter-spacing:3px;font-weight:bold}
section{background:white;margin:18px 0;padding:3%;break-inside:avoid}
h2{font-size:22px;margin:0 0 8px}b{color:#00736d;margin-right:12px}
p{color:#486074;margin:8px 0 18px}div{overflow:auto}svg,table{width:100%}
table{border-collapse:collapse;font-size:15px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:9px;border-bottom:1px solid #e1e8eb;white-space:nowrap}
th{background:#e5f3ef}th:first-child,td:first-child{text-align:left}
@media print{body{background:white}main{padding:0}header{color:#17334a;background:white}th,td{font-size:10px;padding:4px}}
"""


def export(folder, title, series, period, data, aligned, rows):
    """Export full-precision CSVs plus an HTML page with an embedded chart."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    shared = next(iter(aligned.values()))
    page = [f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{escape(title)}</title>',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            f'<style>{STYLE}</style><main><header><small>TRENDLYZER / TIME SERIES</small>',
            f'<h1>{escape(title)}</h1>{escape(series.label(0))} to {escape(series.label(-1))}'
            f' &nbsp; · &nbsp; {len(series)} observations &nbsp; · &nbsp; Period {period}</header>',
            '<section><h2>How smoothing changes the series</h2>'
            '<p>Gray lines show the original observations. Each colored line shows a smoothed series.</p>',
            chart(series, aligned), '</section>']
    for i, (name, headers, body, note) in enumerate(_tables(data, rows, shared), 1):
        with (folder / f"{i:02}_{name.lower()}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(headers)
            writer.writerows(body)
        page.append(f'<section><h2><b>{i:02}</b>{name}</h2><p>{escape(note)}</p><div><table>')
        for j, row in enumerate([headers, *body]):
            tag = "th" if j == 0 else "td"
            cells = "".join(f"<{tag}>{escape(cell(x))}</{tag}>" for x in row)
            page.append(f"<tr>{cells}</tr>")
        page.append("</table></div></section>")
    path = folder / "report.html"
    path.write_text("".join(page) + "</main></html>", encoding="utf-8")
    return path
