from dataclasses import dataclass
from datetime import date

PORTAL = "data_portal"
RELEASE = "press_release"


@dataclass
class RateItem:
    metric: str
    period: date  # first day of the reference month
    rate: float  # percent per year
    source: str  # PORTAL or RELEASE
    url: str
