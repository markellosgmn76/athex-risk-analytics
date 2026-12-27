# Data sources and provenance

The following sources are selected for research, not a claim that every source permits redistribution. No paid products were purchased. Public access/availability is different from a data redistribution license; price observations, downloaded workbooks and raw manifests remain in the local git-ignored `data/` directory. Only code, source references and acquisition/quality metadata are versioned.

| Source | Purpose | Status on 2026-12-27 |
| --- | --- | --- |
| [Yahoo Finance](https://finance.yahoo.com/), [yfinance docs](https://ranaroussi.github.io/yfinance/index.html) | Daily OHLCV and provider-adjusted close, actions | Live acquisition attempted for all assets; see report |
| [Euronext Athens statistical products](https://athens.euronext.com/en/more-options/announcements/statproducts-securities) / [End-of-day data](https://athens.euronext.com/en/more-options/announcements/statistics-end-day-values-home-page) | Official reference, closing data, corporate actions and instrument identities | Source/catalog consulted; historical bulk quotes not purchased or acquired |
| [Bank of Greece share indices](https://www.bankofgreece.gr/en/statistics/financial-markets-and-interest-rates/share-price-indices-of-the-athens-exchange) | Official monthly Composite/General Index reference | Two actual workbooks downloaded and inspected |
| [Capital.gr NBG historical closes](https://www.capital.gr/finance/historycloses/%CE%95%CE%A4%CE%95/?page=10) | Independent manual cross-check candidate | Site identified; no automated scraping or price reconciliation performed |
| [ECB Data Portal](https://data.ecb.europa.eu/) | Macro factors / future stress analysis | Planned; no data acquired in this milestone |

## Provider symbol evidence

Every current provider mapping is supported by a public quote/history page listed in [assets.json](../config/assets.json). Pages were checked on 2026-12-27. The mapping establishes a provider symbol, not a point-in-time listing history. The config also records known corporate event evidence where independently found. In particular, OTE uses Yahoo's **HTO.AT**, Allwyn uses **ALWN.AT**, and METLEN PLC uses **MTLN.AT**.

## Reports from the actual acquisition

- [Daily coverage report](../reports/coverage_2026-12-27.md)
- [Machine-readable daily coverage](../reports/coverage_2026-12-27.json)
- [Official monthly benchmark workbook metadata](../reports/bog_reference_2026-12-27.json)
- [Data quality findings and review gates](../reports/data_quality_findings_2026-12-27.md)

## Reproduction

From the repository root in an environment with network access and appropriate source-use rights:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m athex_risk.data_report --start 2010-01-01 --end 2026-12-27 --acknowledge-personal-use
.\.venv\Scripts\python.exe -m athex_risk.reference_data --acknowledge-personal-use
```

The daily batch exits non-zero if any selected instrument fails, and still writes the report. Raw prices are persisted only for schema-validated snapshots. Each successful snapshot has a checksum and a date-stamped, unique directory. The generated batch report and official reference report remain local under `data/`; only carefully reviewed metadata is committed. A later run may differ because the provider revises historic prices, corporate actions and symbol mappings.

Before publication or commercial use, check provider terms and data rights. Do not copy raw data into the repository.
