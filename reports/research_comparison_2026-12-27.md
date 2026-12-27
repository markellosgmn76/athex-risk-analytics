# Research risk comparison — exploratory, not production validated

Generated 2026-12-27T18:42:00.989100+00:00; source: Yahoo Finance adjusted-close snapshots; aggregate research estimates.
No raw price observations or return series are published.
Panel: 9 equities, 2,711 aligned return observations, 2016-01-05 to 2026-12-23. Train/test: 1897/814.
Excluded candidate pairs: 18; large retained single-asset moves (>25% absolute): 8.
Hypothetical portfolio: EUR 100,000; latest 250 observed returns for historical and normal methods.

## Next-observation risk

| Confidence | Method | VaR (EUR) | ES (EUR) | Test exceptions | Kupiec p | Christoffersen IND p | CC p |
|---|---|---:|---:|---:|---:|---:|---:|
| 95% | Historical | 1,588.79 | 2,512.71 | 42/814 | 0.8352 | 0.0001 | 0.0007 |
| 95% | Parametric normal | 1,726.94 | 2,202.79 | 38/814 | 0.6607 | 0.0000 | 0.0001 |
| 95% | Gaussian GARCH(1,1) | 2,509.15 | 3,179.50 | 27/814 | 0.0192 | 0.0106 | 0.0025 |
| 95% | C++ normal Monte Carlo | 1,727.93 | 2,207.69 | — | — | — | — |
| 99% | Historical | 3,023.34 | 4,327.15 | 11/814 | 0.3389 | 0.0000 | 0.0000 |
| 99% | Parametric normal | 2,503.00 | 2,888.89 | 14/814 | 0.0611 | 0.0000 | 0.0000 |
| 99% | Gaussian GARCH(1,1) | 3,602.43 | 4,146.05 | 9/814 | 0.7658 | 0.0026 | 0.0102 |
| 99% | C++ normal Monte Carlo | 2,512.04 | 2,895.86 | — | — | — | — |

Monte Carlo is a numerical approximation to the same normal law, not independent evidence. Standard backtests are on retained observation sequences; gap-aware results are in JSON.

## Deterministic stress scenarios

| Scenario | Python P&L (EUR) | C++ P&L (EUR) |
|---|---:|---:|
| Uniform -10% | -10,000.00 | -10,000.00 |
| Bank-led shock | -6,666.67 | -6,666.67 |
| Energy-led shock | -8,666.67 | -8,666.67 |

## Out-of-sample portfolio comparison

| Portfolio | Annualized arithmetic return | Annualized volatility |
|---|---:|---:|
| Equal weight | 27.91% | 16.92% |
| Train-only minimum variance | 23.08% | 16.25% |

Native OCaml actual-data parity executed: False. Native C++ execution: True.

## Assumptions and limitations

- Fixed daily-rebalanced equal-weight hypothetical portfolio; no costs or leverage.
- Nine selected current equities; survivorship and selection bias.
- Provider adjusted prices and exchange calendar not independently verified.
- Positive volume and aligned consecutive provider dates; removed pairs not imputed.
- One retained observation ahead, a proxy for a trading day; gaps complicate GARCH and backtests.
- Backtest standard UC/IND/CC uses retained observations; gap-aware IND excludes discontinuities and CC is unavailable when gaps exist.
- GARCH fitted on first 70%, fixed parameters updated recursively on realized returns.
- Annualization uses 252 as a convention, not verified session count.
- No raw prices, individual returns or forecast series are published.
