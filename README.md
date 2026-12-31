# ATHEX Risk Analytics

**Quantitative Market Risk Modelling & Portfolio Analysis**

A personal, educational portfolio project exploring how historical market data from the Athens Stock Exchange can be transformed into interpretable equity-risk estimates. The goal is to demonstrate quantitative reasoning, reproducible data handling, software engineering and model evaluation at a junior analyst level.

**Research prototype — not an investment product, live market feed or independently validated risk system.**

## Try it first

### [Open the downloadable HTML demo →](demo/ATHEX_Risk_Analytics.html)

1. Open the linked file on GitHub and click **Download raw file** (or download it from the repository ZIP).
2. Open `ATHEX_Risk_Analytics.html` in your browser.
3. Switch between 95% and 99% confidence, change the hypothetical portfolio nominal and inspect the comparative results, backtests, stress scenarios and allocations.
4. Select **Methodology & guide** to read the embedded instructions, formulas, code walkthrough and limitations.

The standalone demo needs **no server, package installation, API key or internet connection** to display the embedded published aggregate results. External source/documentation links need internet access. Changing the nominal scales existing EUR estimates; it does not fit new models or download fresh data.

[Quantitative Formula Handbook (Greek / English terminology)](docs/ATHEX_Quantitative_Formula_Handbook.html) · [Separate methodology HTML](ui/methodology.html) · [Research results](reports/research_comparison_2026-12-27.md) · [Data quality audit](reports/data_quality_findings_2026-12-27.md) · [Automated checks](https://github.com/markellosgmn76/athex-risk-analytics/actions)

## What the project does

- Acquires historical daily equity data and records data provenance, missing observations and known market closures.
- Transforms selected series into aligned returns and stores them locally in SQLite.
- Estimates historical and parametric Value at Risk (VaR), Expected Shortfall (ES), Gaussian GARCH(1,1), and univariate Monte Carlo.
- Evaluates rolling forecasts with Kupiec and Christoffersen backtests, runs hypothetical stress scenarios, and compares an equal-weight portfolio with a training-only minimum-variance allocation.
- Exports aggregate findings to an interactive original HTML research terminal and a Power BI reporting pack.

![ATHEX research pipeline: data, validation, risk engines and reporting](docs/images/architecture.svg)

## Research experiment

The acquisition targeted 15 equities and the General Index, with 14 equity snapshots passing initial schema checks. Eleven span at least a decade; nine selected equities are used in the published research experiment.

| | |
| --- | ---: |
| Research period | Jan 2016 – Dec 2026 |
| Aligned historical returns | 2,711 |
| Training / holdout | 1,897 / 814 |
| Hypothetical portfolio | EUR 100,000 |
| Historical VaR at 99% | EUR 3,023.34 |
| Historical ES at 99% | EUR 4,327.15 |

![99% VaR and Expected Shortfall comparison, generated from actual published aggregate results](docs/images/risk_comparison.svg)

Historical VaR exceeds the normal parametric estimate in this window. C++ Monte Carlo approximates the same normal law as the analytic estimate; it is not an independent model confirmation. The rolling backtests flag conditional-coverage rejection at one or both confidence levels, which is reported rather than hidden. The General Index daily response was rejected, so no independent daily benchmark comparison is claimed.

Full analysis: [comparison report](reports/research_comparison_2026-12-27.md) · [coverage](reports/coverage_2026-12-27.md) · [source provenance](docs/DATA_SOURCES.md).

## Technologies

| Technology | Role |
| --- | --- |
| Python (NumPy, pandas, SciPy) | ETL, risk reference, econometrics, backtesting, optimization |
| C++20 | Fixed-position stress and univariate normal Monte Carlo, executed in the research run |
| OCaml | Pure financial mathematics, empirical historical VaR/ES CLI; synthetic native parity tested, actual-data parity pending |
| SQL / SQLite | Local auditable research store |
| HTML / CSS / JavaScript | Interactive aggregate risk terminal and technical handbook |
| Power BI / Power Query M / DAX | [Reporting pack](powerbi/README.md): six aggregate tables, measures and report-build guide; Desktop PBIX validation pending |
| SAP HANA | [Optional sandbox adapter](sap/README.md): schema, analytics, dry-run loader; no live HANA or ERP deployment |
| pytest / GitHub Actions | Unit tests, native compiler checks, cross-language parity and offline demo tests |

## Reproduce the project (optional)

The demo is the fastest way to review the project. To run the source UI locally on Windows:

```powershell
git clone https://github.com/markellosgmn76/athex-risk-analytics.git
cd athex-risk-analytics
py -3 -m http.server 8000 --bind 127.0.0.1
```

Open [http://localhost:8000/ui/](http://localhost:8000/ui/). For the underlying data acquisition, native builds, Python tests and report generation, follow [the development guide](docs/DEVELOPMENT.md).

## Limitations and next steps

The provider snapshot contains adjusted closes and documented coverage issues, including the 2015 market closure, missing rows, zero-volume observations and corporate-event boundaries. The full exchange calendar, equity adjustments and independent daily prices are not yet verified. No missing prices were invented; raw provider prices remain local, and only aggregate results and audit metadata are published. Stress shocks and Monte Carlo draws are explicitly hypothetical.

The current scope is intentionally bounded. Actual-data OCaml parity, an independently verified benchmark, browser/desktop validation of the reporting deliverables, and model-quality improvements remain future exercises. [Development roadmap](docs/ROADMAP.md).

---

Maintained as a learning and portfolio project by [Markellos (markellosgmn76)](https://github.com/markellosgmn76).
