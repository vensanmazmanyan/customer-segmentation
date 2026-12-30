import csv
import io
from datetime import datetime

import scrapy

from market_rates.items import PORTAL, RateItem
from market_rates.metrics import METRICS


class EcbPortalSpider(scrapy.Spider):
    """Downloads the official series from the ECB Data Portal."""

    name = "ecb_portal"
    url = "https://data-api.ecb.europa.eu/service/data/MIR/{}?format=csvdata"

    async def start(self):
        for metric in METRICS.values():
            yield scrapy.Request(self.url.format(metric.series), cb_kwargs={"metric": metric.name})

    def parse(self, response, metric):
        for row in csv.DictReader(io.StringIO(response.text)):
            if row["OBS_VALUE"] in ("", "NaN"):
                continue
            period = datetime.strptime(row["TIME_PERIOD"], "%Y-%m").date()
            yield RateItem(metric, period, float(row["OBS_VALUE"]), PORTAL, response.url)
