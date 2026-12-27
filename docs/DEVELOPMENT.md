# Development and reproduction

For a quick, installation-free review, download and open the [standalone HTML demo](../demo/ATHEX_Risk_Analytics.html). It embeds only the versioned aggregate research report.

## Windows PowerShell

From the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
```

For the source UI, run `py -3 -m http.server 8000 --bind 127.0.0.1` and open [http://localhost:8000/ui/](http://localhost:8000/ui/). Never expose a server rooted in a folder containing local raw market observations.

## Acquisition

Review [data sources and rights](DATA_SOURCES.md), then collect fresh snapshots locally only if the intended use and provider terms allow it. The exclusive end date can be changed to an appropriate date. A batch that rejects any asset returns nonzero but retains the audit report.

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m athex_risk.data_report --start 2010-01-01 --end 2026-12-27 --acknowledge-personal-use
.\.venv\Scripts\python.exe -m athex_risk.reference_data --acknowledge-personal-use
```

Original provider responses, normalized prices, checksums and detailed local manifests remain under git-ignored `data/`. Current provider values can change. Do not expect a later download to match the published historical snapshot.

## Native checks and fresh risk experiment (Linux/WSL)

Install C++20-capable g++ and OCaml compiler and the Python requirements. Use the coverage JSON matching the newly collected local snapshot hashes. Replace `YOUR_RUN` with the actual run directory.

```bash
mkdir -p _build
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror cpp/risk_cli.cpp -o _build/risk_cli
(cd ocaml && ocamlc -o ../_build/ocaml_risk risk_statistics.ml risk_cli.ml)
PYTHONPATH=src python -m athex_risk.research_report \
  --coverage data/reports/YOUR_RUN/coverage.json \
  --output data/research_comparison.json \
  --cpp _build/risk_cli --ocaml _build/ocaml_risk
ATHEX_CPP_CLI="$PWD/_build/risk_cli" ATHEX_OCAML_CLI="$PWD/_build/ocaml_risk" python -m pytest -v
```

The published report ran C++ on actual-data-derived parameters but not OCaml actual-data parity. Running the latter locally is a next exercise. See [the calculation guide](../ui/methodology.html) and [Milestone 01](MILESTONE_01.md).

## Reporting and documentation

- [Power BI pack](../powerbi/README.md) includes export commands, Power Query, DAX, relationships and manual Desktop acceptance checks.
- [SAP HANA adapter](../sap/README.md) is optional and requires an authorized isolated sandbox for live execution.
- Regenerate the standalone HTML and diagram images only from the reviewed committed aggregate report:

```bash
python scripts/build_demo.py
python scripts/build_readme_images.py
node tests/test_terminal.cjs
python -m pytest -q
```

The DOM contract exercises confidence switching and nominal rescaling in source and offline modes. It checks that the offline demo needs no HTTP request. This is not a substitute for visual testing in a real browser.
