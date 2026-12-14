"""Run the monthly flights study. Add --full to print every table."""
import argparse
from pathlib import Path

from trendlyzer import TimeSeries, full_report


def main():
    """Show the main results and save the supporting evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="print all analysis tables")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = root / "outputs"
    output.mkdir(exist_ok=True)

    flights = TimeSeries.from_monthly_csv(root / "data" / "flights.csv", "passengers")
    report = full_report(flights, period=12, reserve=True, future=12,
                         title="Monthly airline passengers (thousands)")
    print(report if args.full else report.summary())

    report.save_html(output / "flights_report.html", flights)
    report.save_charts(output, flights)
    report.save(output / "flights_report.txt")
    report.save(output / "flights_report.md")
    report.save_csv(output / "tables")
    print(f"Open {output / 'flights_report.html'} for charts and all {len(report.tables)} tables.")


if __name__ == "__main__":
    main()
