"""Optional, explicit SAP HANA import of the aggregate reporting pack.

Default mode reads and validates the package locally without a network connection.
Live mode requires the user's authorized HANA sandbox, installed hdbcli, and pre-created schema.
"""
import argparse
import csv
import hashlib
import json
import math
import re
from datetime import date
from getpass import getpass
from pathlib import Path

from athex_risk.reporting_export import KEYS, SCHEMA

INTS = {"WindowObservations", "TrainObservations", "TestObservations", "EligibleReturnRows",
        "ExcludedCandidatePairs", "LargeAssetMoves", "Equities", "NativeCpp", "NativeOcaml",
        "Forecasts", "Exceptions", "GapAwareOmittedTransitions", "ProviderRows",
        "KnownClosureRows", "TenYearSpan", "InResearchPanel", "ModelReady"}
FLOATS = {"CapitalEUR", "Confidence", "VaRRatio", "ESRatio", "VaREUR", "ESEUR",
          "ExpectedExceptions", "KupiecP", "ChristoffersenIndP", "ChristoffersenCCP",
          "GapAwareIndP", "PythonPnLEUR", "CppPnLEUR", "AnnualizedArithmeticReturn",
          "AnnualizedVolatility", "Weight"}
DATES = {"FirstReturnDate", "LastReturnDate", "FirstDate", "LastDate"}


def parse_value(column, value):
    if value == "":
        return None
    if column in INTS:
        return int(value)
    if column in FLOATS:
        result = float(value)
        if not math.isfinite(result):
            raise ValueError(f"Nonfinite {column}")
        return result
    if column in DATES:
        return date.fromisoformat(value)
    return value


def read_pack(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema_version"] != 1 or set(manifest["tables"]) != {f"{t}.csv" for t in SCHEMA}:
        raise ValueError("Unsupported reporting pack")
    result = {}
    for table, columns in SCHEMA.items():
        path = folder / f"{table}.csv"
        info = manifest["tables"][path.name]
        if hashlib.sha256(path.read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError(f"Checksum mismatch: {path.name}")
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != columns:
                raise ValueError(f"Incorrect fields: {path.name}")
            rows = []
            seen = set()
            for row in reader:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError(f"Malformed CSV row: {table}")
                parsed = tuple(parse_value(k, row[k]) for k in columns)
                key = tuple(parsed[columns.index(k)] for k in KEYS[table])
                if None in key or key in seen or parsed[0] != manifest["run_id"]:
                    raise ValueError(f"Invalid record identity: {table}")
                seen.add(key)
                rows.append(parsed)
        if len(rows) != info["rows"]:
            raise ValueError(f"Row count mismatch: {table}")
        result[table] = rows
    if len(result["Run"]) != 1:
        raise ValueError("Exactly one snapshot required per pack")
    return result


def import_hana(tables, schema, address, port, user):
    # Identifier is never supplied directly from unvalidated user or CSV text.
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,126}", schema):
        raise ValueError("Use a simple authorized research schema name")
    from hdbcli import dbapi
    connection = dbapi.connect(address=address, port=port, user=user,
                               password=getpass("SAP HANA password: "),
                               encrypt=True, sslValidateCertificate=True)
    try:
        connection.setautocommit(False)
        cursor = connection.cursor()
        try:
            for table, columns in SCHEMA.items():
                fields = ", ".join(f'"{c}"' for c in columns)
                placeholders = ", ".join("?" for _ in columns)
                # Table and column names are from our fixed schema; all values are bound.
                cursor.executemany(f'INSERT INTO "{schema}"."{table}" ({fields}) VALUES ({placeholders})',
                                   tables[table])
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            cursor.close()
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path("powerbi/data"))
    parser.add_argument("--execute", action="store_true", help="Opt in to database INSERTs")
    parser.add_argument("--schema")
    parser.add_argument("--address")
    parser.add_argument("--port", type=int)
    parser.add_argument("--user")
    args = parser.parse_args()
    tables = read_pack(args.folder)
    print("Validated aggregate package:", {name: len(rows) for name, rows in tables.items()})
    if not args.execute:
        print("Dry run: no network or database changes.")
        return
    if not all([args.schema, args.address, args.port, args.user]) or not 1 <= args.port <= 65535:
        parser.error("--execute requires --schema, --address, --port and --user")
    import_hana(tables, args.schema, args.address, args.port, args.user)
    print("Import committed.")


if __name__ == "__main__":
    main()
