"""Reporting contract and offline SQL compatibility tests; no SAP/DAX runtime."""
import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest

from athex_risk.reporting_export import SCHEMA, build_tables, export

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/research_comparison_2026-12-27.json"
COVERAGE = ROOT / "reports/coverage_2026-12-27.json"
PACK = ROOT / "powerbi/data"

spec = importlib.util.spec_from_file_location("hana_loader", ROOT / "sap/load_hana.py")
hana = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hana)


def test_deterministic_export(tmp_path):
    result = export(REPORT, COVERAGE, tmp_path)
    assert {name: info["rows"] for name, info in result["tables"].items()} == {
        "Run.csv": 1, "Risk.csv": 8, "Stress.csv": 3, "Portfolio.csv": 2,
        "Weight.csv": 18, "Coverage.csv": 16,
    }
    for file in PACK.iterdir():
        assert file.read_bytes() == (tmp_path / file.name).read_bytes()


def test_source_corruption_rejected():
    report, coverage = map(lambda p: json.loads(p.read_bytes()), (REPORT, COVERAGE))
    report["source_sha256"]["nbg"] = "bad"
    with pytest.raises(ValueError, match="snapshot mismatch"):
        build_tables(report, coverage, "test")


def test_pack_tampering_rejected(tmp_path):
    export(REPORT, COVERAGE, tmp_path)
    p = tmp_path / "Risk.csv"
    p.write_bytes(p.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        hana.read_pack(tmp_path)


def test_sql_compatibility_and_acceptance():
    tables = hana.read_pack(PACK)
    # Exercise SQL in SQLite ONLY. "COLUMN" is a HANA-specific storage directive.
    ddl = (ROOT / "sap/schema.sql").read_text().replace("CREATE COLUMN TABLE", "CREATE TABLE")
    with sqlite3.connect(":memory:") as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(ddl)
        for t, cols in SCHEMA.items():
            fields = ", ".join(f'"{c}"' for c in cols)
            placeholders = ",".join("?" for _ in cols)
            values = [tuple(x.isoformat() if hasattr(x, "isoformat") else x for x in row) for row in tables[t]]
            db.executemany(f'INSERT INTO "{t}" ({fields}) VALUES ({placeholders})', values)
        # Reconcile published numerical examples, including missing-not-zero semantics.
        row = db.execute('SELECT "VaREUR", "ESEUR", "Exceptions", "Forecasts", "ExpectedExceptions" '
                         'FROM "Risk" WHERE "Model" = ? AND "Confidence" = ?', ("Historical", .99)).fetchone()
        assert row == pytest.approx((3023.34, 4327.15, 11, 814, 8.14), abs=.005)
        assert db.execute('SELECT "Forecasts" FROM "Risk" WHERE "Model" LIKE ?', ("C++%",)).fetchall() == [(None,), (None,)]
        assert db.execute('SELECT COUNT(*), SUM("ProviderRows"), SUM("KnownClosureRows"), SUM("InResearchPanel") FROM "Coverage"').fetchone() == (16, 47893, 275, 9)
        assert db.execute('SELECT SUM("Weight") FROM "Weight" GROUP BY "Portfolio"').fetchall()[0][0] == pytest.approx(1)
        assert db.execute('SELECT MAX(ABS("CppPnLEUR" - "PythonPnLEUR")) FROM "Stress"').fetchone()[0] == pytest.approx(0, abs=1e-8)
        # Run all analytical SELECT statements (no data mutation).
        sql = (ROOT / "sap/analytics.sql").read_text()
        # sqlite executes script and syntax-checks all statements.
        db.executescript(sql)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
