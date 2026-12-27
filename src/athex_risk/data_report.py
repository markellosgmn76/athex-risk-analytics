"""Collect real provider snapshots and report coverage without publishing price rows.

The report is an acquisition/quality audit, not model validation. It does not
infer a trading calendar or stitch instrument histories across corporate events.
"""
import argparse
import hashlib
import json
import time
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

import pandas as pd

from athex_risk.market_data import ATHENS, collect

# Euronext Athens history: closure 29 June 2015, re-opening 3 August 2015.
# https://athens.euronext.com/en/about/the-athexgroup/our-history
KNOWN_CLOSURE_START = pd.Timestamp('2015-06-29')
KNOWN_CLOSURE_END = pd.Timestamp('2015-08-03')


def tenth_anniversary(first: date) -> date:
    try:
        return first.replace(year=first.year + 10)
    except ValueError:  # Feb 29 to a non-leap year
        return first.replace(year=first.year + 10, day=28)


def digest(path: Path) -> str:
    """Return the SHA-256 checksum of the exact snapshot bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize_snapshot(asset: dict, snapshot: Path, start: date, end: date) -> dict:
    """Read a local snapshot and produce metadata-only coverage statistics."""
    manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
    if (manifest["asset_id"] != asset["id"]
            or manifest["provider_symbol"] != asset["provider_symbol"]
            or manifest["requested_start_inclusive"] != start.isoformat()
            or manifest["requested_end_exclusive"] != end.isoformat()):
        raise ValueError("Snapshot identity or requested interval mismatch.")
    for name in ("history.csv", "prices.csv"):
        if digest(snapshot / name) != manifest["sha256"][name]:
            raise ValueError("Snapshot checksum mismatch.")
    frame = pd.read_csv(snapshot / "prices.csv", parse_dates=["date"])
    dates = frame["date"]
    if (dates.empty or dates.isna().any() or not dates.is_unique
            or not dates.is_monotonic_increasing):
        raise ValueError("Normalized dates must be non-empty, unique and ascending.")
    first, last = dates.iloc[0].date(), dates.iloc[-1].date()
    if (len(frame) != manifest["observations"] or first.isoformat() != manifest["first_session"]
            or last.isoformat() != manifest["last_session"] or not start <= first <= last < end):
        raise ValueError("Manifest and normalized observations disagree.")
    if asset.get("listing_not_before") and first < date.fromisoformat(asset["listing_not_before"]):
        raise ValueError("Provider returned observations before the documented initial listing.")
    gaps = dates.diff().dt.days.dropna()
    boundary = asset.get("known_boundary")
    span = (last - first).days
    closed = (dates >= KNOWN_CLOSURE_START) & (dates < KNOWN_CLOSURE_END)
    return {
        "asset_id": asset["id"],
        "name": asset["name"],
        "kind": asset["kind"],
        "provider_symbol": asset["provider_symbol"],
        "status": "schema_validated",
        "first_session": first.isoformat(),
        "last_session": last.isoformat(),
        "observations": len(frame),
        "span_calendar_days": span,
        "has_ten_year_span": last >= tenth_anniversary(first),
        "known_closure_rows": int(closed.sum()),
        "rows_outside_known_closure": int((~closed).sum()),
        "max_calendar_gap_days": int(gaps.max()) if not gaps.empty else 0,
        "gaps_over_7_calendar_days": int((gaps > 7).sum()),
        "zero_volume_rows": int((frame["volume"] == 0).sum()),
        "known_boundary_date": boundary["date"] if boundary else None,
        "observations_before_known_boundary": int((dates < pd.Timestamp(boundary["date"])).sum())
            if boundary else None,
        "retrieved_at_utc": manifest["retrieved_at_utc"],
        "provider_library_version": manifest["provider_library_version"],
        "snapshot_sha256": manifest["sha256"]["prices.csv"],
        "model_ready": False,
        "review_note": "Calendar, corporate actions, identity continuity and independent price checks pending.",
    }


def failure(asset: dict, exc: Exception) -> dict:
    """Keep failures visible without leaking exception payloads or market values."""
    text = str(exc)
    if "checksum" in text.lower():
        reason = "checksum_mismatch"
    elif "currency" in text.lower() or "identity" in text.lower():
        reason = "identity_check_failed"
    elif "non-finite" in text.lower() or "missing" in text.lower():
        reason = "missing_or_invalid_observations"
    elif "no observations" in text.lower() or "no price data" in text.lower():
        reason = "empty_provider_response"
    elif "OHLC" in text:
        reason = "inconsistent_ohlc"
    elif "before the documented" in text:
        reason = "pre_listing_rows"
    elif "volume" in text.lower():
        reason = "invalid_volume"
    elif "429" in text or "rate limit" in text.lower():
        reason = "rate_limited"
    else:
        reason = "acquisition_or_validation_error"
    return {
        "asset_id": asset["id"], "name": asset["name"],
        "kind": asset["kind"], "provider_symbol": asset.get("provider_symbol"),
        "status": "failed", "error_type": type(exc).__name__,
        "reason": reason, "model_ready": False,
    }


def render_report(rows: list[dict], start: date, end: date, generated: str) -> str:
    """Render a public-safe, metadata-only Markdown report."""
    valid = [r for r in rows if r["status"] == "schema_validated"]
    ten = [r for r in valid if r["has_ten_year_span"]]
    total = sum(r["observations"] for r in valid)
    lines = [
        "# Historical data acquisition report",
        "",
        f"- Generated at UTC: {generated}",
        f"- Requested interval: {start.isoformat()} (inclusive) to {end.isoformat()} (exclusive)",
        f"- Instruments attempted: {sum(r['status'] != 'not_attempted' for r in rows)} of {len(rows)} selected",
        f"- Schema-validated snapshots: {len(valid)}",
        f"- Validated snapshots spanning at least ten calendar years: {len(ten)}",
        f"- Schema-validated provider rows (not verified sessions): {total:,}",
        f"- Rows on documented 2015 market-closure dates: {sum(r['known_closure_rows'] for r in valid):,}",
        f"- Rows outside that known closure (still not fully calendar-validated): {sum(r['rows_outside_known_closure'] for r in valid):,}",
        "- Model-ready snapshots: 0 (independent validation pending)",
        "",
        "This report contains acquisition metadata and quality counts only; no price or volume observations.",
        "A ten-year span is not proof of ten years of complete trading-calendar coverage.",
        "",
        "| Instrument | Symbol | Result | First | Last | Rows | 10y span | Max gap (days) | Gaps >7 days | Zero volume rows | Known closure rows | Pre-boundary rows |",
        "|---|---|---|---|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        def cell(key):
            value = row.get(key)
            return "—" if value is None else str(value)
        label = "Yes" if row.get("has_ten_year_span") else ("No" if row["status"] == "schema_validated" else "—")
        status = row["status"] if row["status"] == "schema_validated" else row.get("reason", row["status"])
        lines.append(
            f"| {row['name']} | {cell('provider_symbol')} | {status} | {cell('first_session')} | "
            f"{cell('last_session')} | {cell('observations')} | {label} | {cell('max_calendar_gap_days')} | "
            f"{cell('gaps_over_7_calendar_days')} | {cell('zero_volume_rows')} | {cell('known_closure_rows')} | {cell('observations_before_known_boundary')} |"
        )
    lines += [
        "", "## Interpretation", "",
        "- Calendar gaps are between consecutive observed dates, not missing trading sessions. Long gaps may reflect suspensions or closures.",
        "- A pre-boundary count means provider rows precede a documented corporate event under the present provider symbol; it does not prove continuity.",
        "- Known closure rows are flagged using the official 2015 closure from June 29 until reopening on August 3: https://athens.euronext.com/en/about/the-athexgroup/our-history . They are not actual trading sessions and must be excluded from a model-ready trading-session panel. No full calendar audit is implied.",
        "- Zero-volume rows outside the known closure require venue/instrument-specific review, not automatic deletion. For an index, volume has a different interpretation.",
        "- No prices were imputed, no predecessor series was stitched, and no model was fitted.",
        "- Inspect the individual local manifest and official corporate action/calendar information before model use.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--asset", action="append", help="Repeat to limit collection; default is all configured assets.")
    parser.add_argument("--acknowledge-personal-use", action="store_true")
    args = parser.parse_args()
    if not args.acknowledge_personal_use:
        parser.error("Review source terms for local personal research before collection.")
    if args.start >= args.end or args.end > datetime.now(ATHENS).date():
        parser.error("Use a valid interval ending no later than today in Athens.")
    assets = json.loads(Path("config/assets.json").read_text(encoding="utf-8"))
    ids = {a["id"] for a in assets}
    if args.asset and not set(args.asset) <= ids:
        parser.error("Unknown asset ID.")
    selected = [a for a in assets if not args.asset or a["id"] in args.asset]
    rows = []
    for asset in selected:
        try:
            if asset["mapping_status"] != "provider_page_confirmed" or not asset["provider_symbol"]:
                raise ValueError("Unverified provider identity.")
            snapshot = collect(asset, args.start, args.end, Path("data/raw"))
            row = summarize_snapshot(asset, snapshot, args.start, args.end)
        except Exception as exc:
            row = failure(asset, exc)
        rows.append(row)
        print(f"{asset['id']}: {row['status']} {row.get('observations', row.get('reason', ''))}", flush=True)
        if row.get("reason") == "rate_limited":
            print("Provider rate limited requests; stopping without retry.", flush=True)
            for remaining in selected[len(rows):]:
                rows.append({"asset_id": remaining["id"], "name": remaining["name"],
                             "kind": remaining["kind"], "provider_symbol": remaining["provider_symbol"],
                             "status": "not_attempted", "reason": "rate_limit_stop", "model_ready": False})
            break
        time.sleep(1)
    timestamp = datetime.now(timezone.utc)
    generated = timestamp.isoformat()
    directory = Path("data/reports") / (timestamp.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8])
    directory.mkdir(parents=True)
    payload = {"generated_at_utc": generated, "requested_start_inclusive": args.start.isoformat(),
               "requested_end_exclusive": args.end.isoformat(), "instruments": rows}
    (directory / "coverage.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (directory / "coverage.md").write_text(render_report(rows, args.start, args.end, generated), encoding="utf-8")
    print(f"Metadata reports: {directory}", flush=True)
    if any(row["status"] != "schema_validated" for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
