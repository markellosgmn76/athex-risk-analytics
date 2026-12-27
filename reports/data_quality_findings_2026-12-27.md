# Data quality findings — 2026-12-27

This is a report of an actual local acquisition conducted on 27 December 2026 (not a synthetic market dataset). Raw files are excluded from Git. The metadata is available in [coverage.json](coverage_2026-12-27.json), [coverage.md](coverage_2026-12-27.md), and [Bank of Greece workbook metadata](bog_reference_2026-12-27.json).

## Yahoo Finance daily data

- Provider/library: Yahoo Finance via yfinance 1.9.0, using the original provider responses and adjusted-close column; no automatic price repair, no imputations.
- Requested range: 2010-01-01 inclusive to 2026-12-27 exclusive, ending before the current Athens session date.
- 16 requests (15 equities and one index). 14 equities passed the initial numerical, identity, date and OHLC schema gates. Total 47,893 provider rows; 11 of those series span at least ten calendar years. Not one has passed full trading-calendar, corporate-action and independent-price validation.
- NBG: 4,224 provider rows dated 2010-01-04 to 2026-12-23. Alpha Bank, METLEN PLC and AIA have much shorter returned histories; do not extend them artificially.

### DQ-01 — Rows on the documented market closure (critical)

Euronext Athens' [official history](https://athens.euronext.com/en/about/the-athexgroup/our-history) records market closure on 2015-06-29 and reopening on 2015-08-03. Each of the 11 long-span, schema-validated series includes 25 dated rows in that closure interval, all with zero volume (275 total). They are not actual trading sessions. These dates must be excluded in a future trading-session dataset; the provider snapshots remain unchanged. After flagging them, 47,618 schema-validated provider rows lie outside this one known closure, not necessarily on verified sessions. The full official exchange trading calendar, closures/holidays and individual suspensions are still required.

### DQ-02 — Failed schema gates (critical)

Both rejected source responses returned 4,224 dated rows spanning 2010-01-04 to 2026-12-23 on a diagnostic re-request on 2026-12-27:

| Symbol | Rows with missing OHLC/adjusted-close | Inside 2015 closure | Outside closure |
| --- | ---: | ---: | --- |
| TPEIR.AT | 1 | 0 | 2025-12-22 |
| GD.AT | 27 | 25 | 2012-01-02; 2016-05-03 |

These were rejected rather than filled. The affected Piraeus date coincides with a documented listing following absorption of Piraeus Financial Holdings; the exchange must be checked for continuity/prices for that date. The two benchmark dates outside the closure also require official calendar and data checks; do not assume they are missing *trading* sessions. See [Piraeus listing notice](https://athens.euronext.com/en/more-options/announcements/listing-approval-and-start-trading-piraeus-bank-sa).

### DQ-03 — Identity and corporate events (critical)

The current symbol is not a permanent instrument identifier. The source registry records known event dates and exchange/issuer evidence: Alpha Bank (2025-06-30), Eurobank (2025-12-15), Piraeus (2025-12-22), METLEN PLC (2025-08-04), Allwyn/former OPAP (2026-03-17), and AIA IPO (2024-02-07). EUROB.AT and ALWN.AT returned pre-boundary rows; provider-level historical continuity is not enough to validate economic continuity. Research predecessor ISINs, exchange ratios and adjustments before joining or interpreting such histories. The current universe also introduces survivorship bias in historical research.

## Bank of Greece — official monthly reference

Downloaded both Excel files from the Bank of Greece [share price indices page](https://www.bankofgreece.gr/en/statistics/financial-markets-and-interest-rates/share-price-indices-of-the-athens-exchange).

| Workbook | Frequency | First numeric month | Last numeric month | Numeric months | Missing/invalid months |
| --- | --- | --- | --- | ---: | ---: |
| Historical indices | Monthly | 2001-01 | 2023-12 | 275 | 1 (2015-07) |
| Recent indices | Monthly | 2022-01 | 2026-11 | 59 | 0 |

All 24 overlapping General/Composite Index monthly closes agreed within 0.01 index points. July 2015 is absent/non-numeric in the historical workbook, consistent with the official closure. This is a useful independent monthly reference; it does not validate any daily Yahoo close or individual equity, and we must not interpolate daily observations from it. Both workbooks are excluded from Git; source URLs, coverage and SHA-256 digests are recorded in the accompanying JSON report.

## Next validation gates

1. Obtain and validate the exchange's actual trading calendar; distinguish holidays and instrument suspensions from missing data.
2. Resolve corporate-action/identifier histories in a point-in-time instrument master.
3. Independently cross-check daily prices and adjustment conventions, and resolve or keep rejected series quarantined.
4. Only then derive aligned returns and model-ready datasets. No model-ready series or risk metrics are claimed here.
