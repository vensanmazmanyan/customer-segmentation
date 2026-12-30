from datetime import date
from pathlib import Path

import pytest
from scrapy.http import HtmlResponse, TextResponse

from market_rates.items import PORTAL
from market_rates.spiders.ecb_portal import EcbPortalSpider
from market_rates.spiders.ecb_releases import EcbReleasesSpider

FIXTURES = Path(__file__).parent / "fixtures"
BASE = "https://www.ecb.europa.eu/press/stats/mfi/html/"


def page(name):
    return HtmlResponse(BASE + name, body=(FIXTURES / f"{name}.html").read_bytes(), encoding="utf-8")


def release_links(months):
    return [r.url.removeprefix(BASE)[:14] for r in EcbReleasesSpider(months=months).parse(page("index"))]


def test_index_follows_english_releases_newest_first():
    assert release_links(24) == ["ecb.mir2612~27", "ecb.mir260731~", "ecb.mir2607~f2", "ecb.mir.2311~7"]


def test_index_respects_number_of_months():
    assert len(release_links("2")) == 2


@pytest.mark.parametrize(
    "name, period, expected",
    [
        ("release_2026_10", date(2026, 10, 1), {"consumer_loan": 7.91, "house_purchase": 3.71, "overnight_deposit": 0.32}),
        # both loan rates in one sentence: "at 3.80% and 3.54%, respectively"
        ("release_2026_07", date(2026, 7, 1), {"consumer_loan": 7.60, "house_purchase": 3.54, "overnight_deposit": 0.28}),
        ("release_2020_03", date(2020, 3, 1), {"consumer_loan": 5.46, "house_purchase": 1.39, "overnight_deposit": 0.02}),
    ],
)
def test_release_text(name, period, expected):
    items = list(EcbReleasesSpider().parse_release(page(name)))
    assert {i.metric: i.rate for i in items} == expected
    assert {i.period for i in items} == {period}


def test_release_without_rates_yields_nothing():
    html = b"<title>Euro area bank interest rate statistics: May 2026</title><main>No figures at 5.00% here</main>"
    assert list(EcbReleasesSpider().parse_release(HtmlResponse(BASE, body=html, encoding="utf-8"))) == []


def test_portal_series_skips_empty_values():
    body = "KEY,TIME_PERIOD,OBS_VALUE\nx,2026-09,16.51\nx,2026-10,\n"
    items = list(EcbPortalSpider().parse(TextResponse("https://example.org", body=body, encoding="utf-8"), "card_credit"))
    assert [(i.metric, i.period, i.rate, i.source) for i in items] == [("card_credit", date(2026, 9, 1), 16.51, PORTAL)]
