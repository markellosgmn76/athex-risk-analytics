# Power BI reporting pack

## Scope and status

A reproducible six-table aggregate data model is generated from the existing real-provider-derived risk experiment and coverage audit. It contains no individual provider prices, daily returns or per-observation forecasts. The CSVs and their checksums have been tested locally; Power Query and DAX are supplied for manual Desktop validation. No PBIX report has been authored or opened in Power BI Desktop yet, and no Power BI Service deployment is claimed.

The data represents one research run: fixed hypothetical EUR 100,000 portfolio, nine equities, 2,711 aligned return observations, 814 holdout observations. Calendar and corporate-action verification remain incomplete. Stress shocks and Monte Carlo draws are hypothetical. Models estimate risk, not future investment performance.

## 1. Reproduce the export

Run from the repository root:

```bash
PYTHONPATH=src python -m athex_risk.reporting_export \
  --research reports/research_comparison_2026-12-27.json \
  --coverage reports/coverage_2026-12-27.json --output powerbi/data
```

In Windows PowerShell, first set `$env:PYTHONPATH = "src"`, then run the command on one line without Unix continuation backslashes. The exported `manifest.json` includes the source and table SHA-256 digests and row counts. The same input bytes produce the same output bytes.

## 2. Logical model

```mermaid
erDiagram
  Run ||--o{ Risk : "RunId"
  Run ||--o{ Stress : "RunId"
  Run ||--o{ Portfolio : "RunId"
  Run ||--o{ Weight : "RunId"
  Run ||--o{ Coverage : "RunId"
```

| Table | Grain | Rows in current export |
|---|---|---:|
| Run | One reporting snapshot | 1 |
| Risk | Snapshot × confidence × method | 8 |
| Stress | Snapshot × scenario | 3 |
| Portfolio | Snapshot × allocation method | 2 |
| Weight | Snapshot × allocation × instrument | 18 |
| Coverage | Snapshot × attempted instrument | 16 |

In Model view, create five **one-to-many, single-direction** relationships from `Run[RunId]` (one) to each fact's `RunId` (many). Do not join facts directly. Portfolio or confidence filters affect only the relevant fact; Weight has its own portfolio selection. Use single-select run and confidence slicers. If multiple runs are added in the future, do not aggregate overlapping samples or risk estimates without a newly defined methodology.

## 3. Build the report in Desktop

1. Download/install Power BI Desktop from [Microsoft](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop).
2. Open **Transform data** and create the six queries using [PowerQuery.md](PowerQuery.md). Set the absolute local folder first.
3. Close & Apply; confirm that the row counts match the manifest. Set numeric columns (other than intentional weights) to **Do not summarize** where appropriate.
4. Configure the relationships above. Disable auto-detected fact-to-fact relationships if present.
5. Paste each measure from [measures.dax](measures.dax) using Modeling → New measure. Use semicolon separators instead of commas only if your Desktop regional settings require them.
6. Optional: import [theme.json](theme.json) via View → Themes → Browse for themes. Apply EUR currency formatting to monetary measures, Percentage to confidence/ratios/returns/volatility/weights, decimal with at least six places to p-values (very small p-values must not be presented as exact zero). Format counts as integers.
7. Save a local PBIX after evaluating the acceptance checks. Only publish aggregate data, never the source price or return rows.

## 4. Dashboard specification

| Page | Visuals | User questions |
|---|---|---|
| Market Risk | Confidence slicer (single select), clustered bar VaR vs ES by model; table with model and difference vs Normal | How do model tail estimates differ at equal confidence? |
| Backtesting | Matrix with method, forecasts, observed and expected exceptions, rate, Kupiec/IND/CC p-values; conditional formatting below 0.05 | Do estimates pass frequency and independence diagnostics? |
| Stress | Scenario table, Python and C++ P&L, parity difference; negative P&L chart | What happens in deliberately hypothetical shocks? |
| Portfolio | Two allocation methods vs test-period arithmetic return and volatility; weights chart filtered to one portfolio | Did training-only minimum variance reduce observed holdout risk? |
| Data Quality | Candidate/validated/research instrument cards; coverage table with first/last dates, counts and flags | Which histories are provisional, rejected or excluded? |

Risk metrics, p-values, portfolio-level return/volatility and alternative scenarios are **not additive**. The DAX measures guard ambiguous contexts with BLANK; use one model and confidence for KPI cards (or a visual with model rows). Historical/normal/GARCH backtests each evaluate the same holdout, so exception counts must not be summed across models. Monte Carlo has no independent rolling backtest and should show blanks. A p-value below 0.05 is a rejection flag, not proof of investment effectiveness; these are unverified research estimates.

## 5. Acceptance checks

With the current run and confidence 99%:

- Historical VaR = EUR 3,023.34; ES = EUR 4,327.15 (rounded).
- Parametric normal VaR = EUR 2,503.00; C++ normal Monte Carlo VaR = EUR 2,512.04.
- Historical exceptions = 11 of 814; expected exceptions = 8.14; exception rate = 1.35135%.
- Historical Kupiec p ≈ 0.338930; Christoffersen CC p ≈ 0.0000118211 (reject at 5%).
- Uniform -10% shock = -EUR 10,000 in Python and C++; parity difference = zero.
- Minimum variance portfolio weights sum to 100%; annualized holdout volatility ≈ 16.25%.
- 16 candidate instruments, 14 schema-valid, 9 included in experiment; 47,893 provider rows and 275 known closure rows. These counts describe the source data audit, not the clean nine-equity panel.
- Multi-model total for VaR/ES, or multi-confidence total, must be BLANK. Monte Carlo exception rate must be BLANK.

The source-data acceptance checks are automated in Python; direct Power BI Desktop/DAX-engine verification remains manual.

## Sources

- [Microsoft: star-schema guidance](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)
- [Microsoft: SELECTEDVALUE](https://learn.microsoft.com/en-us/dax/selectedvalue-function)
- [Microsoft: Power Query SAP HANA connector](https://learn.microsoft.com/en-gb/power-bi/connect-data/desktop-sap-hana)
