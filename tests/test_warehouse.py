from datetime import date

import pytest
from scrapy.exceptions import DropItem

from market_rates import warehouse
from market_rates.items import PORTAL, RELEASE, RateItem
from market_rates.pipelines import ValidationPipeline


def month(back):
    """First day of the month `back` months ago."""
    today = date.today()
    index = today.year * 12 + today.month - 1 - back
    return date(index // 12, index % 12 + 1, 1)


def item(back=2, rate=16.5, metric="card_credit", source=PORTAL):
    return RateItem(metric, month(back), rate, source, "https://example.org")


@pytest.fixture
def con():
    with warehouse.connect(":memory:") as connection:
        yield connection


@pytest.mark.parametrize("bad", [item(metric="unknown"), item(rate=165), item(back=-2)])
def test_validation_rejects(bad):
    with pytest.raises(DropItem):
        ValidationPipeline().process_item(bad)


def test_validation_accepts():
    assert ValidationPipeline().process_item(item()) == item()


def test_running_twice_updates_instead_of_duplicating(con):
    warehouse.upsert(con, [item(rate=16.5)])
    warehouse.upsert(con, [item(rate=16.6)])
    assert con.execute("SELECT rate FROM rates").fetchall() == [(16.6,)]


def test_checks_pass_on_good_data(con):
    warehouse.upsert(con, [item(3), item(2), item(2, 16.55, source=RELEASE)])
    assert warehouse.run_checks(con) == {}
    assert warehouse.compared(con) == 1


@pytest.mark.parametrize(
    "items, failed",
    [
        ([], "no official data"),
        ([item(4), item(2)], "months missing in an official series"),
        ([item(9), item(8)], "official series out of date"),
        ([item(2), item(2, 17.5, source=RELEASE)], "press release differs from the official series"),
    ],
)
def test_checks_find_problems(con, items, failed):
    warehouse.upsert(con, items)
    assert list(warehouse.run_checks(con)) == [failed]


def test_export_has_one_row_per_month(con, tmp_path):
    warehouse.upsert(con, [item(3), item(2), item(2, 0.3, "overnight_deposit"), item(2, 9, source=RELEASE)])
    assert warehouse.export_csv(con, tmp_path / "rates.csv") == 2
    assert (tmp_path / "rates.csv").read_text().splitlines()[0] == "period,card_credit,overnight_deposit"
