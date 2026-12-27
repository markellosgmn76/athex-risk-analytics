"""Download and audit official Bank of Greece monthly index workbooks.

The reports contain only provenance, coverage and overlap counts. Never treat
monthly closes as daily observations or forward-fill them into a trading panel.
"""
import argparse
import hashlib
import json
import math
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

from openpyxl import load_workbook

SOURCES = {
    "historical": "https://www.bankofgreece.gr/RelatedDocuments/Athens_stock_market_indices.xlsx",
    "recent": "https://www.bankofgreece.gr/RelatedDocuments/Athens_stock_market_indices_2024.xlsx",
}
MONTHS = {name: n for n, name in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def month_key(value) -> str:
    """Normalize workbook month labels without locale-dependent parsing."""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m")
    if isinstance(value, str):
        month, year = value.strip().split("-")
        if month not in MONTHS or len(year) != 2 or not year.isdigit():
            raise ValueError(f"Unrecognized month label: {value!r}")
        return f"{2000 + int(year):04d}-{MONTHS[month]:02d}"
    raise ValueError(f"Unrecognized month label: {value!r}")


def inspect(path: Path, key: str) -> tuple[dict, dict]:
    """Inspect the General/Composite first series, not the entire workbook."""
    data = path.read_bytes()
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["Stock Market Indices"]
        rows = list(sheet.iter_rows(min_row=3, max_row=4, values_only=True))
        label = rows[1][1]
        if not isinstance(label, str) or not any(name in label for name in ("General Index", "Composite Share Price Index")):
            raise ValueError("Unexpected first index series label.")
        series = {}
        for header, value in zip(rows[0][2:], rows[1][2:]):
            if header is None:
                continue
            month = month_key(header)
            if month in series:
                raise ValueError("Duplicate month.")
            series[month] = float(value) if isinstance(value, (int, float)) and math.isfinite(value) and value > 0 else None
        if not series or list(series) != sorted(series):
            raise ValueError("Missing or unordered monthly headers.")
        valid = {k: v for k, v in series.items() if v is not None}
        if not valid:
            raise ValueError("No numeric monthly observations.")
        metadata = {
            "dataset": key, "source_url": SOURCES[key], "filename": path.name,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data), "sheet": sheet.title, "series": label,
            "frequency": "monthly", "first_month": min(valid), "last_month": max(valid),
            "numeric_months": len(valid), "missing_or_nonpositive_months": len(series) - len(valid),
            "missing_month_labels": [month for month, value in series.items() if value is None],
        }
        return metadata, valid
    finally:
        workbook.close()


def metadata_report(directory: Path) -> dict:
    entries, values = {}, {}
    for key, url in SOURCES.items():
        name = url.rsplit("/", 1)[-1]
        entries[key], values[key] = inspect(directory / name, key)
    overlap = set(values["historical"]) & set(values["recent"])
    matched = sum(abs(values["historical"][m] - values["recent"][m]) <= 0.01 for m in overlap)
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "workbooks": entries, "comparison": {"overlap_months": len(overlap),
            "matching_within_0_01_index_points": matched, "disagreements": len(overlap) - matched},
        "limitations": "Monthly index closes; not a daily market benchmark, not a calendar validation, no constituent-level prices.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect-local", type=Path, help="Inspect existing copies instead of downloading.")
    parser.add_argument("--acknowledge-personal-use", action="store_true")
    args = parser.parse_args()
    if not args.acknowledge_personal_use:
        parser.error("Review source terms for local research before downloading or inspecting data.")
    if args.inspect_local:
        directory = args.inspect_local
    else:
        directory = Path("data/reference/bog") / uuid4().hex
        directory.mkdir(parents=True)
        for url in SOURCES.values():
            request = Request(url, headers={"User-Agent": "ATHEX-Risk-Analytics/0.1 (personal research)"})
            with urlopen(request, timeout=30) as response:
                data = response.read(10_000_001)
            if len(data) > 10_000_000 or not data.startswith(b"PK"):
                raise ValueError("Unexpected workbook size or file signature.")
            (directory / url.rsplit("/", 1)[-1]).write_bytes(data)
    report = metadata_report(directory)
    (directory / "reference_metadata.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
