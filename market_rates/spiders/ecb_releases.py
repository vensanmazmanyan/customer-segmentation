import re
from datetime import datetime

import scrapy

from market_rates.items import RELEASE, RateItem
from market_rates.metrics import METRICS

RELEASE_LINK = re.compile(r"/ecb\.mir\.?(\d{6}|\d{4})[^/]*\.en\.html$")
TITLE = re.compile(r"interest rate statistics: (\w+ \d{4})")


class EcbReleasesSpider(scrapy.Spider):
    """Reads interest rates from the text of the monthly ECB press releases."""

    name = "ecb_releases"
    start_urls = ["https://www.ecb.europa.eu/press/stats/mfi/html/index.en.html"]

    def __init__(self, months=24, **kwargs):
        super().__init__(**kwargs)
        self.months = int(months)

    def parse(self, response):
        releases = {}
        for href in response.css("a::attr(href)").getall():
            if match := RELEASE_LINK.search(href):
                releases[match[1]] = href  # key: publication date, 2612 or 260902
        if not releases:
            self.logger.error("No press releases found, the page layout may have changed: %s", response.url)
        for key in sorted(releases, reverse=True)[: self.months]:
            yield response.follow(releases[key], self.parse_release)

    def parse_release(self, response):
        title = TITLE.search(" ".join(response.css("title::text, h1::text").getall()))
        if not title:
            self.logger.error("No reference month found: %s", response.url)
            return
        period = datetime.strptime(title[1], "%B %Y").date()
        text = " ".join(" ".join(response.css("main ::text").getall()).split())
        for metric in METRICS.values():
            if metric.subject is None:
                continue
            if (rate := metric.find(text)) is not None:
                yield RateItem(metric.name, period, rate, RELEASE, response.url)
            else:
                self.logger.warning("%s not mentioned in the release for %s", metric.name, title[1])
