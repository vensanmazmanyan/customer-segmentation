"""The interest rates collected by the pipeline.

`series` is the key in the ECB Data Portal (dataset MIR). `subject` is the wording for
the same rate in a press release; None if the releases do not mention it.
"""
import re
from dataclasses import dataclass

# What follows the subject:
#   "... increased by 9 basis points to 7.91%"
#   "... remained broadly unchanged at 3.80% and 3.54%, respectively"
_VALUE = r"(?P<between>[^%]{0,120}?)\b(?:to|at) (?P<first>-?\d+\.\d+)%(?: and (?:at )?(?P<second>-?\d+\.\d+)%,? respectively)?"


@dataclass(frozen=True)
class Metric:
    name: str
    label: str
    series: str
    subject: str | None = None

    def find(self, text):
        """Returns the rate from the text of a press release, or None."""
        if self.subject is None or not (match := re.search(self.subject + _VALUE, text)):
            return None
        # Two rates in one sentence: "A and B ... at 1% and 2%, respectively".
        # If another subject follows before the values, this one is A, otherwise B.
        if match["second"] and " and " not in match["between"]:
            return float(match["second"])
        return float(match["first"])


METRICS = {
    m.name: m
    for m in (
        Metric("card_credit", "Extended credit card credit", "M.U2.B.A2Z3.A.R.A.2250.EUR.N"),
        Metric("overdraft", "Revolving loans and overdrafts", "M.U2.B.A2Z1.A.R.A.2250.EUR.N"),
        Metric(
            "consumer_loan",
            "New loans for consumption",
            "M.U2.B.A2B.A.R.A.2250.EUR.N",
            r"new loans to households for consumption(?! with)",
        ),
        Metric(
            "house_purchase",
            "New loans for house purchase (composite)",
            "M.U2.B.A2C.AM.R.A.2250.EUR.N",
            r"new loans to households for house purchase",
        ),
        Metric(
            "overnight_deposit",
            "Overnight deposits",
            "M.U2.B.L21.A.R.A.2250.EUR.N",
            r"overnight deposits from households",
        ),
    )
}
