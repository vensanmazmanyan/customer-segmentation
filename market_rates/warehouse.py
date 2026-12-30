"""DuckDB storage, quality checks and export."""
from pathlib import Path

import duckdb

from market_rates.items import PORTAL, RELEASE

SCHEMA = """
CREATE TABLE IF NOT EXISTS rates (
    metric     VARCHAR NOT NULL,
    period     DATE NOT NULL,
    source     VARCHAR NOT NULL,
    rate       DOUBLE NOT NULL,
    url        VARCHAR NOT NULL,
    loaded_at  TIMESTAMP DEFAULT current_timestamp,
    PRIMARY KEY (metric, period, source)
);
"""

# Published values are revised slightly later on, so small differences are expected
TOLERANCE = 0.1

CHECKS = {
    "months missing in an official series": """
        SELECT metric, min(period) AS first, max(period) AS last, count(*) AS months
        FROM rates WHERE source = $portal GROUP BY metric
        HAVING count(*) <> date_diff('month', min(period), max(period)) + 1
    """,
    "official series out of date": """
        SELECT metric, max(period) AS last FROM rates WHERE source = $portal GROUP BY metric
        HAVING max(period) < current_date - INTERVAL 4 MONTH
    """,
    "press release differs from the official series": f"""
        SELECT r.metric, r.period, r.rate AS press_release, p.rate AS official
        FROM rates r JOIN rates p USING (metric, period)
        WHERE r.source = $release AND p.source = $portal AND abs(r.rate - p.rate) > {TOLERANCE}
    """,
}


def connect(path):
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(SCHEMA)
    return con


def upsert(con, items):
    rows = [(i.metric, i.period, i.source, i.rate, i.url) for i in items]
    if rows:
        con.executemany(
            "INSERT OR REPLACE INTO rates (metric, period, source, rate, url) VALUES (?, ?, ?, ?, ?)", rows
        )


def run_checks(con):
    """Returns the failed checks as {description: rows}."""
    failed = {}
    if not con.execute("SELECT count(*) FROM rates WHERE source = ?", [PORTAL]).fetchone()[0]:
        failed["no official data"] = []
    for name, sql in CHECKS.items():
        params = {k: v for k, v in (("portal", PORTAL), ("release", RELEASE)) if f"${k}" in sql}
        if rows := con.execute(sql, params).fetchall():
            failed[name] = rows
    return failed


def summary(con):
    return con.execute("""
        SELECT source, count(*) AS rows, count(DISTINCT metric) AS metrics, min(period), max(period)
        FROM rates GROUP BY source ORDER BY source
    """).fetchall()


def compared(con):
    """Number of press release values with an official counterpart."""
    return con.execute(
        "SELECT count(*) FROM rates r JOIN rates p USING (metric, period) WHERE r.source = ? AND p.source = ?",
        [RELEASE, PORTAL],
    ).fetchone()[0]


def export_csv(con, path):
    """Writes the official series as one row per month and one column per metric."""
    wide = con.execute("""
        PIVOT (SELECT period, metric, rate FROM rates WHERE source = 'data_portal')
        ON metric USING first(rate) ORDER BY period
    """).df()
    wide["period"] = wide["period"].dt.strftime("%Y-%m-%d")
    wide.to_csv(path, index=False)
    return len(wide)
