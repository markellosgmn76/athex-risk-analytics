# Development roadmap

Status: exploratory research prototype, not production-validated. Actual provider snapshots are the input to an aggregate-only research experiment; the raw files are local.

- [x] Establish candidate universe: 15 equities and one benchmark.
- [x] Identify provider mappings, validate snapshots and record SHA-256 provenance.
- [x] Attempt live acquisition for all 16 targets and audit Bank of Greece monthly reference; publish metadata-only reports.
- [x] Create conservative research panel of nine equities from 2016, without imputing rejected rows; store locally in SQLite.
- [ ] Verify listing identities, corporate actions, full exchange calendar and independent daily prices; resolve rejected series and benchmark.
- [x] Implement OCaml simple/log returns, fixed-quantity P&L, and empirical historical VaR/ES CLI.
- [x] Implement C++20 deterministic stress and univariate normal Monte Carlo CLI.
- [x] Implement Python reference historical/parametric VaR and ES, Gaussian GARCH, Kupiec and Christoffersen, global minimum variance.
- [x] Run aggregate exploratory risk comparison on actual-data-derived returns, with chronological holdout and C++ stress parity.
- [ ] Run OCaml actual-data parity locally and record output; validate native functions in synthetic CI.
- [ ] Extend C++ to correlated multi-asset Monte Carlo and benchmark native performance.
- [ ] Add robust residual diagnostics, Student-t GARCH, efficient frontier and independent benchmark comparison.
- [x] Build original responsive static risk terminal and full HTML methodology guide.
- [x] Package a single-file offline portfolio demo with embedded aggregate results, usage instructions and mathematical handbook; verify DOM contract and generation consistency.
- [ ] Review the demo visually in a browser and collect user feedback before expanding scope.
- [ ] Implement API/backend, database migrations/PostgreSQL and dynamic research runs.
- [x] Generate tested aggregate reporting CSVs, Power Query M, DAX measures, model/visual specification and theme.
- [ ] Import and evaluate the DAX/Power Query in Power BI Desktop, create/save the PBIX and capture validated report screenshots.
- [x] Add SAP HANA target schema, read-only analytics and opt-in Python loader; verify package dry-run and SQL compatibility on SQLite.
- [ ] Optional: run the loader in an authorized SAP HANA sandbox and connect Power BI; native HANA execution is not yet verified.
- [ ] Build research notebooks and walk through code/math step by step.
- [ ] Package application, broaden automated validation and document final limitations.

Market risk is the primary scope. Credit default modelling is outside this repository.
