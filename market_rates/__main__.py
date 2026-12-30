"""Runs the complete pipeline: collect, store, check, export.

    python -m market_rates --months 24
"""
import argparse
import os
import sys

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from market_rates import warehouse


def main():
    parser = argparse.ArgumentParser(prog="market_rates", description=__doc__.splitlines()[0])
    parser.add_argument("--months", type=int, default=24, help="number of press releases to read (default: 24)")
    parser.add_argument("--db", default="data/warehouse.duckdb")
    parser.add_argument("--export", default="data/market_rates.csv")
    args = parser.parse_args()

    os.environ.setdefault("SCRAPY_SETTINGS_MODULE", "market_rates.settings")
    settings = get_project_settings()
    settings.set("DUCKDB_PATH", args.db)
    process = CrawlerProcess(settings)
    process.crawl("ecb_portal")
    process.crawl("ecb_releases", months=args.months)
    process.start()

    with warehouse.connect(args.db) as con:
        for source, rows, metrics, first, last in warehouse.summary(con):
            print(f"{source}: {rows} values, {metrics} metrics, {first:%Y-%m} to {last:%Y-%m}")
        failed = warehouse.run_checks(con)
        for name, rows in failed.items():
            print(f"CHECK FAILED: {name}")
            for row in rows:
                print("  ", *row)
        if failed:
            sys.exit(1)
        print(f"All checks passed ({warehouse.compared(con)} press release values within {warehouse.TOLERANCE} points of the official series)")
        print(f"{warehouse.export_csv(con, args.export)} months written to {args.export}")


if __name__ == "__main__":
    main()
