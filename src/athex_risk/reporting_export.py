"""Export an aggregate-only reporting model from versioned research and coverage JSON.

No raw price rows, realized return series, credentials or per-day forecasts are exported.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

# Column order is the CSV / Power Query / SAP HANA contract.
SCHEMA = {
    "Run": ["RunId", "GeneratedAtUtc", "Status", "FirstReturnDate", "LastReturnDate",
            "CapitalEUR", "WindowObservations", "TrainObservations", "TestObservations",
            "EligibleReturnRows", "ExcludedCandidatePairs", "LargeAssetMoves", "Equities",
            "NativeCpp", "NativeOcaml"],
    "Risk": ["RunId", "Confidence", "Model", "VaRRatio", "ESRatio", "VaREUR", "ESEUR",
             "Forecasts", "Exceptions", "ExpectedExceptions", "KupiecP", "ChristoffersenIndP",
             "ChristoffersenCCP", "GapAwareIndP", "GapAwareOmittedTransitions"],
    "Stress": ["RunId", "Scenario", "PythonPnLEUR", "CppPnLEUR"],
    "Portfolio": ["RunId", "Portfolio", "AnnualizedArithmeticReturn", "AnnualizedVolatility"],
    "Weight": ["RunId", "Portfolio", "AssetId", "Symbol", "Weight"],
    "Coverage": ["RunId", "AssetId", "Name", "Symbol", "Status", "FirstDate", "LastDate",
                 "ProviderRows", "KnownClosureRows", "TenYearSpan", "InResearchPanel", "ModelReady"],
}
KEYS = {
    "Run": ("RunId",), "Risk": ("RunId", "Confidence", "Model"),
    "Stress": ("RunId", "Scenario"), "Portfolio": ("RunId", "Portfolio"),
    "Weight": ("RunId", "Portfolio", "AssetId"), "Coverage": ("RunId", "AssetId"),
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_tables(report: dict, coverage: dict, run_id: str) -> dict:
    if report["schema_version"] != 1:
        raise ValueError("Unsupported research report schema")
    q = report["quality"]
    universe = {a["id"]: a for a in report["universe"]}
    coverage_by_id = {a["asset_id"]: a for a in coverage["instruments"]}
    if len(coverage_by_id) != len(coverage["instruments"]) or len(universe) != len(report["universe"]):
        raise ValueError("Duplicate asset identities")
    for asset, digest in report["source_sha256"].items():
        if coverage_by_id[asset].get("snapshot_sha256") != digest:
            raise ValueError(f"Coverage snapshot mismatch: {asset}")
    if set(report["source_sha256"]) != set(universe):
        raise ValueError("Research universe/source mismatch")
    tables = {name: [] for name in SCHEMA}

    def append(table, *values):
        columns = SCHEMA[table]
        if len(values) != len(columns) - 1:
            raise ValueError(f"Invalid record width: {table}")
        tables[table].append(dict(zip(columns, (run_id, *values))))

    capital = report["capital_eur"]
    if not math.isfinite(capital) or capital <= 0:
        raise ValueError("Invalid portfolio capital")
    append("Run", report["generated_at_utc"], report["status"], q["first_return_date"],
           q["last_return_date"], capital, report["window_observations"],
           report["train_observations"], report["test_observations"], q["eligible_return_rows"],
           q["excluded_candidate_pairs"], q["large_asset_moves_abs_gt_25pct"], len(universe),
           int(report["simulation"]["native_cpp"]), int(report["simulation"]["native_ocaml"]))
    for level in report["comparisons"]:
        c = level["confidence"]
        if not 0 < c < 1:
            raise ValueError("Invalid confidence")
        for model in level["models"]:
            bt = model["backtest"]
            if not (math.isclose(model["var_eur"], model["var"] * capital, abs_tol=1e-8)
                    and math.isclose(model["es_eur"], model["es"] * capital, abs_tol=1e-8)):
                raise ValueError("Risk ratios do not reconcile to EUR")
            if model["es"] < model["var"] - 1e-12:
                raise ValueError("Expected shortfall below VaR")
            if bt is not None:
                if not 0 <= bt["exceptions"] <= bt["forecasts"] or not math.isclose(
                        bt["expected_exceptions"], bt["forecasts"] * (1 - c)):
                    raise ValueError("Invalid backtest counts")
                for p in (bt["kupiec_p"], bt["christoffersen_ind_p"], bt["christoffersen_cc_p"]):
                    if p is not None and not 0 <= p <= 1:
                        raise ValueError("Invalid p-value")
            bt_values = (None,) * 8 if bt is None else (
                bt["forecasts"], bt["exceptions"], bt["expected_exceptions"],
                bt["kupiec_p"], bt["christoffersen_ind_p"], bt["christoffersen_cc_p"],
                bt["gap_aware"]["christoffersen_ind_p"], bt["gap_aware"]["omitted_transitions"])
            append("Risk", c, model["model"], model["var"], model["es"],
                   model["var_eur"], model["es_eur"], *bt_values)
    for s in report["stress"]:
        append("Stress", s["scenario"], s["python_pnl_eur"], s["cpp_pnl_eur"])
    for label, stats_key, weights_key in [
        ("Equal weight", "equal_weight_test", "equal_weights"),
        ("Minimum variance", "minimum_variance_test", "minimum_variance_weights"),
    ]:
        stats, weights = report["portfolios"][stats_key], report["portfolios"][weights_key]
        if set(weights) != set(universe) or not math.isclose(sum(weights.values()), 1, abs_tol=1e-8):
            raise ValueError("Portfolio weight mismatch")
        if any(not 0 <= w <= 1 for w in weights.values()):
            raise ValueError("Weight outside long-only bounds")
        append("Portfolio", label, stats["annualized_arithmetic_return"], stats["annualized_volatility"])
        for asset, weight in weights.items():
            append("Weight", label, asset, universe[asset]["symbol"], weight)
    for instrument in coverage["instruments"]:
        asset = instrument["asset_id"]
        append("Coverage", asset, instrument["name"], instrument.get("provider_symbol"),
               instrument["status"], instrument.get("first_session"), instrument.get("last_session"),
               instrument.get("observations"), instrument.get("known_closure_rows"),
               None if "has_ten_year_span" not in instrument else int(instrument["has_ten_year_span"]),
               int(asset in universe), int(instrument["model_ready"]))
    for name, rows in tables.items():
        seen = set()
        for row in rows:
            key = tuple(row[k] for k in KEYS[name])
            if key in seen:
                raise ValueError(f"Duplicate primary key: {name}")
            seen.add(key)
            if any(isinstance(v, float) and not math.isfinite(v) for v in row.values()):
                raise ValueError(f"Nonfinite aggregate: {name}")
    return tables


def export(report_path: Path, coverage_path: Path, output: Path):
    report_bytes = report_path.read_bytes()
    coverage_bytes = coverage_path.read_bytes()
    report_hash = hashlib.sha256(report_bytes).hexdigest()
    coverage_hash = hashlib.sha256(coverage_bytes).hexdigest()
    # Both immutable source files define the reporting snapshot.
    run_id = hashlib.sha256((report_hash + coverage_hash).encode()).hexdigest()[:16]
    tables = build_tables(json.loads(report_bytes), json.loads(coverage_bytes), run_id)
    output.mkdir(parents=True, exist_ok=True)
    metadata = {}
    for name, rows in tables.items():
        path = output / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=SCHEMA[name], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)  # None becomes an empty CSV field, not a zero.
        metadata[path.name] = {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = {"schema_version": 1, "run_id": run_id, "source_report": report_path.name,
                "source_report_sha256": report_hash, "coverage_report": coverage_path.name,
                "coverage_report_sha256": coverage_hash, "tables": metadata,
                "classification": "aggregate research output; no raw provider observations",
                "power_bi_validation": "manual Desktop validation pending",
                "sap_hana_validation": "live database validation pending"}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--research", required=True, type=Path)
    parser.add_argument("--coverage", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.research, args.coverage, args.output), indent=2))


if __name__ == "__main__":
    main()
