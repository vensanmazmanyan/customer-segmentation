import pytest

from market_rates.metrics import METRICS


@pytest.mark.parametrize(
    "metric, sentence, rate",
    [
        # Original wording from ECB press releases: two rates in one sentence
        (
            "overnight_deposit",
            "The euro area composite interest rate for new deposits with agreed maturity from households and the interest "
            "rate for overnight deposits from households showed also no change in June 2020, at 0.27% and at 0.02%, respectively.",
            0.02,
        ),
        (
            "overnight_deposit",
            "new deposits with agreed maturity from households and for overnight deposits from households unchanged "
            "at 0.25% and 0.01%, respectively",
            0.01,
        ),
        (
            "consumer_loan",
            "and the one on new loans to households for consumption stayed almost constant at 1.33% and 5.23%, respectively.",
            5.23,
        ),
        # The subject comes first, so the first value belongs to it
        (
            "overnight_deposit",
            "The rate on overnight deposits from households and the one on deposits redeemable at notice "
            "stayed constant at 0.01% and 0.34%, respectively.",
            0.01,
        ),
        # Only part of the loans, not the overall rate
        (
            "consumer_loan",
            "new loans to households for consumption with a floating rate and an initial rate fixation period of up to "
            "one year rose by 38 basis points to 4.85%.",
            None,
        ),
        ("card_credit", "overnight deposits from households unchanged at 0.28%", None),
    ],
)
def test_find(metric, sentence, rate):
    assert METRICS[metric].find(sentence) == rate
