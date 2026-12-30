from datetime import date

from scrapy.exceptions import DropItem

from market_rates import warehouse
from market_rates.metrics import METRICS

MIN_RATE, MAX_RATE = -2, 30


class ValidationPipeline:
    """Rejects items that cannot be a monthly interest rate."""

    def process_item(self, item):
        if item.metric not in METRICS:
            raise DropItem(f"unknown metric: {item.metric}")
        if item.period.day != 1 or item.period > date.today():
            raise DropItem(f"invalid period: {item.period}")
        if not MIN_RATE <= item.rate <= MAX_RATE:
            raise DropItem(f"rate out of range: {item.rate}")
        return item


class DuckDBPipeline:
    """Writes items to DuckDB. Running a spider again updates the existing rows."""

    def __init__(self, path):
        self.path = path

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler.settings["DUCKDB_PATH"])

    def open_spider(self):
        self.items = []

    def process_item(self, item):
        self.items.append(item)
        return item

    def close_spider(self):
        with warehouse.connect(self.path) as con:
            warehouse.upsert(con, self.items)
