# Development roadmap

Status: foundation branch under development. The candidate universe is not a verified historical constituent list. Actual local acquisition and metadata reports exist; no model-ready market dataset or calibrated risk results are included.

- [x] Establish candidate universe: 15 equities and one benchmark.
- [x] Identify the first provider mapping and implement daily snapshot validation and provenance.
- [x] Attempt live provider acquisition for all 16 targets and audit official monthly reference files; publish metadata-only reports.
- [ ] Verify listing identities, corporate actions, full calendar coverage, independent prices and usage rights; resolve rejected series.
- [ ] Implement PostgreSQL ingestion and reproducible ETL.
- [x] Implement initial OCaml return and position P&L functions; native compiler and checks passed in CI.
- [x] Write initial C++ deterministic scenario kernel and native checks.
- [ ] Implement OCaml descriptive statistics, volatility, historical VaR, Expected Shortfall and backtests.
- [ ] Implement C++ parametric VaR, correlated Monte Carlo, scenario batches and profile performance.
- [ ] Implement Python GARCH and long-only Markowitz reference optimization.
- [ ] Implement independent cross-language comparisons and rolling out-of-sample forecast validation.
- [ ] Integrate native engines (OCaml CLI and C++ bindings), backend and a simple web UI.
- [ ] Build research notebooks and Power BI reports/DAX measures.
- [x] Verify initial foundation CI across Python, C++ and OCaml.\n- [ ] Expand automated checks, document final model limitations and package the application.

Market risk is the primary scope. Credit default modelling is outside this repository.
