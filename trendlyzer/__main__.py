"""Command line: python -m trendlyzer data.csv --value passengers --period 12."""
import argparse
import sys
from pathlib import Path
from .timeseries import TimeSeries
from .workflow import full_report


def main(argv=None):
    """Load a CSV, build the full tabular report and print or save it."""
    p = argparse.ArgumentParser(prog="trendlyzer", description="Descriptive time-series report from a CSV file.")
    p.add_argument("csv", help="CSV file with a header row, rows in time order")
    p.add_argument("--value", required=True, help="column with the readings")
    p.add_argument("--monthly", nargs=2, metavar=("YEAR", "MONTH"), help="validate consecutive year/month columns")
    p.add_argument("--index", help="numeric time column (default 1, 2, 3, ...)")
    p.add_argument("--labels", nargs="*", default=[], help="columns joined to label each row, e.g. year month")
    p.add_argument("--period", type=int, help="season length (detected when omitted)")
    p.add_argument("--holdout", type=int, default=12, help="forecast horizon of each back-test fold")
    p.add_argument("--folds", type=int, default=3, help="number of rolling back-test origins")
    p.add_argument("--reserve", action="store_true", help="exclude the final block from model selection")
    p.add_argument("--future", type=int, default=0, help="additional steps to forecast")
    p.add_argument("--html", help="save a standalone visual report")
    display = p.add_mutually_exclusive_group()
    display.add_argument("--summary", action="store_true", help="print only the main findings")
    display.add_argument("--quiet", action="store_true", help="skip terminal tables")
    p.add_argument("--style", choices=["grid", "markdown"])
    p.add_argument("--out", help="save the report to this file (.md for Markdown)")
    p.add_argument("--csv-dir", help="also write every table as a CSV file into this folder")
    a = p.parse_args(argv)
    try:
        targets = [Path(t).resolve() for t in (a.csv, a.out, a.html) if t]
        if len(set(targets)) != len(targets):
            raise ValueError("Input, report and HTML files must have distinct paths.")
        if a.monthly and (a.index or a.labels):
            raise ValueError("--monthly supplies its own index and labels.")
        if a.quiet and not (a.out or a.html or a.csv_dir):
            raise ValueError("--quiet requires at least one output destination.")
        series = (TimeSeries.from_monthly_csv(a.csv, a.value, *a.monthly) if a.monthly
                  else TimeSeries.from_csv(a.csv, a.value, a.index, a.labels))
        report = full_report(series, a.period, a.holdout, a.folds, future=a.future, reserve=a.reserve)
        if a.out:
            report.save(a.out, a.style)
        if a.csv_dir:
            report.save_csv(a.csv_dir)
        if a.html:
            report.save_html(a.html, series)
    except (ValueError, OSError) as problem:
        # Bad input is reported as a short message, not a traceback.
        print(f"trendlyzer: error: {problem}", file=sys.stderr)
        return 2
    if not a.quiet:
        print(report.summary() if a.summary else report.render(a.style or "grid"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
