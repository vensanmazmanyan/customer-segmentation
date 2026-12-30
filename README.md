# Credit Card Customer Segmentation

Data-driven segmentation of 8,950 credit-card customers into four behavioral groups, with a recommended action for each group. A web scraping pipeline adds current interest rates from the European Central Bank.

**Stack:** Python · Pandas · Scikit-Learn · UMAP · Scrapy · DuckDB · pytest · GitHub Actions

## Key results

| Segment | Customers | Dominant behavior | Recommended action |
|---------|-----------|------------------|--------------------|
| **Low activity** | 3,988 (45 %) | Rare and small purchases, lowest credit limit | Activation campaigns |
| **Regular small buyers** | 3,367 (38 %) | Purchases almost every month, often in installments, moderate amounts | Installment offers, wide product variety across price points |
| **Cash-advance users** | 1,186 (13 %) | High and frequent cash advances, highest balance, rarely pay in full | Credit products and repayment offers |
| **High spenders** | 409 (5 %) | By far the highest purchases (about 7,700 on average) and payments, highest credit limit | Loyalty and premium offers |

![Segment profiles](figures/cluster_feature_contributions.png)

*Standardized feature means per segment (0 = average customer). Clusters 0 to 3 follow the order of the table.*

## Use case

One-size-fits-all campaigns ignore how differently customers use their cards. This project groups customers by actual usage, so that marketing, credit products and customer retention can address each group separately.

## Data

Public, anonymized dataset with 8,950 customers and 17 features: balance, purchase types and frequencies, cash advances, credit limit, payment behavior and tenure.

All customers are kept. Of the 314 with a missing value, 240 made no payment at all, so their minimum payment is set to 0. The remaining gaps (73 minimum payments, 1 credit limit) are filled with the median. The customer ID serves as an identifier only and is never used as a feature.

## Approach

### 1. Exploration and cleaning

Missing values, distribution of each feature, correlations. Strongest relationships: purchases ↔ one-off purchases (0.92), purchase frequency ↔ installment frequency (0.86), cash-advance frequency ↔ number of cash advances (0.80).

![Correlation heatmap](figures/correlation_heatmap.png)

### 2. Number of segments

Elbow method, silhouette score and a stability test on 100 bootstrap samples, all on standardized features.

![Elbow and silhouette](figures/elbow_silhouette_plot.png)

| Segments | Silhouette score | Unstable samples* |
|----------|------------------|-------------------|
| 3 | 0.25 | 32 % |
| **4** | **0.20** | **2 %** |
| 5 | 0.19 | 32 % |

*\* Share of bootstrap samples that lead to clearly different groups (adjusted Rand index below 0.8).*

Three segments separate slightly better, but the solution is not reliable. Four segments are reproducible and separate regular small buyers from inactive customers.

### 3. Segmentation

K-Means on the standardized features. UMAP projects the result to 3D for visual inspection only; the segments do not depend on it.

![Segments in the UMAP projection](figures/umap.png)

### 4. Market context

The segments are linked to current euro area interest rates. Extended credit card credit costs 16.55 % per year, a new consumer loan 7.91 % (October 2026). This gap matters most for the cash-advance users, who carry the highest balance and rarely pay in full: a consumer loan would cut the interest on their average balance by about half.

![Yearly interest by segment](figures/interest_by_segment.png)

*Illustration at euro area rates. The customer dataset does not state its currency or country.*

## Market data pipeline

The package `market_rates` collects the interest rates, checks them and stores them in a database.

```
ECB press releases ──┐
  (web scraping)     ├─→ validation ─→ DuckDB ─→ quality checks ─→ market_rates.csv
ECB Data Portal ─────┘
  (official series)
```

- **Two sources, one check:** Scrapy spiders read the rates from the text of the monthly press releases and download the official series. Every scraped value is compared with the official one.
- **Quality checks:** missing months, outdated series and deviations stop the export.
- **Repeatable:** running the pipeline again updates existing values instead of duplicating them.
- **Polite crawling:** follows `robots.txt` and its crawl delay of 5 seconds, and caches pages for a day.
- **Tested:** the tests run offline on excerpts of real press releases, on every push.

![Interest rates for households](figures/market_rates.png)

## Limitations

Customer behavior is a continuum: the silhouette scores are low overall and neighboring segments overlap. The recommended actions are derived from the segment profiles and have not been tested in a campaign.

## Getting started

```bash
git clone https://github.com/vensanmazmanyan/customer-segmentation.git
cd customer-segmentation
pip install -r requirements.txt
jupyter lab
```

Run the notebooks in order; each one uses files written by the previous ones. Random seeds are fixed, and all charts are generated by the notebooks.

The repository contains the interest rates as of October 2026. To update them (about two minutes, because of the crawl delay):

```bash
python -m market_rates --months 24
```

Run the tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Project structure

```
├── data/                        # customer dataset, interest rates
├── market_rates/                # web scraping pipeline
│   ├── spiders/                     # press releases, official series
│   ├── metrics.py                   # collected rates and text patterns
│   ├── pipelines.py                 # validation, storage
│   └── warehouse.py                 # DuckDB schema, quality checks, export
├── notebooks/
│   ├── 01_explore_clean.ipynb       # exploration, cleaning
│   ├── 02_optimal_k.ipynb           # number of segments, stability test
│   ├── 03_clustering_umap.ipynb     # segmentation, profiles, visualization
│   └── 04_market_context.ipynb      # interest rates by segment
├── tests/
├── figures/                     # generated charts
├── requirements.txt
└── requirements-dev.txt         # for the pipeline and tests only
```

Interest rates: European Central Bank.
