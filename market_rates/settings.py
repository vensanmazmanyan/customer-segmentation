BOT_NAME = "market_rates"
SPIDER_MODULES = ["market_rates.spiders"]
NEWSPIDER_MODULE = "market_rates.spiders"
USER_AGENT = "market-rates-crawler/1.0"

# Polite crawling: follow robots.txt and its crawl delay of 5 seconds
ROBOTSTXT_OBEY = True
DOWNLOAD_DELAY = 5
DOWNLOAD_DELAY_JITTER = 0
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_TIMEOUT = 60
RETRY_TIMES = 3

# Pages are cached for a day, so repeated runs do not load them again
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 24 * 60 * 60
HTTPCACHE_IGNORE_HTTP_CODES = [403, 404, 429, 500, 502, 503, 504]

ITEM_PIPELINES = {
    "market_rates.pipelines.ValidationPipeline": 100,
    "market_rates.pipelines.DuckDBPipeline": 200,
}
DUCKDB_PATH = "data/warehouse.duckdb"
LOG_LEVEL = "INFO"
TELNETCONSOLE_ENABLED = False
