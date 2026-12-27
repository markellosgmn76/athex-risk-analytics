"""Produce a conservative, locally stored research panel from audited snapshots."""
import hashlib
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from athex_risk.data_report import KNOWN_CLOSURE_START, KNOWN_CLOSURE_END

ASSETS = ("nbg", "ppc", "motor_oil", "helleniq", "ote", "jumbo",
          "gek_terna", "aegean", "eydap")


def snapshot_frame(root: Path, row: dict) -> pd.DataFrame:
    """Find the exact audited file, verify both checksums and recheck values."""
    matches = []
    for path in (root / "data/raw" / row["asset_id"]).glob("*/manifest.json"):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest["sha256"]["prices.csv"] == row["snapshot_sha256"]:
            matches.append((path, manifest))
    if not matches:
        raise ValueError(f"No matching audited snapshot for {row['asset_id']}")
    path, manifest = sorted(matches)[0]
    if (manifest["asset_id"] != row["asset_id"]
            or manifest["provider_symbol"] != row["provider_symbol"]
            or manifest["currency"] != "EUR"):
        raise ValueError("Snapshot identity mismatch")
    for filename in ("history.csv", "prices.csv"):
        if hashlib.sha256((path.parent / filename).read_bytes()).hexdigest() != manifest["sha256"][filename]:
            raise ValueError("Snapshot checksum mismatch")
    f = pd.read_csv(path.parent / "prices.csv", parse_dates=["date"]).set_index("date")
    if (len(f) != row["observations"] or not f.index.is_unique or
            not f.index.is_monotonic_increasing or f.index.hasnans):
        raise ValueError("Snapshot dates or count invalid")
    if (not np.isfinite(f[["adjusted_close", "volume"]].to_numpy()).all() or
            (f.adjusted_close <= 0).any() or (f.volume < 0).any()):
        raise ValueError("Invalid adjusted prices or volumes")
    return f


def aligned_returns(frames: dict[str, pd.DataFrame], start: str):
    """Use consecutive dates in the provider-date union, never bridge rejected rows.

    Positive volume is a conservative screening rule, not proof of trading.
    The actual exchange calendar and adjustment histories remain unverified.
    """
    if not frames:
        raise ValueError("At least one instrument is required")
    prices = pd.concat({k: f.adjusted_close for k, f in frames.items()}, axis=1).sort_index()
    volume = pd.concat({k: f.volume for k, f in frames.items()}, axis=1).reindex(prices.index)
    prices = prices.loc[start:]
    volume = volume.reindex(prices.index)
    closed = (prices.index >= KNOWN_CLOSURE_START) & (prices.index < KNOWN_CLOSURE_END)
    complete = prices.notna().all(axis=1) & volume.notna().all(axis=1)
    positive = (volume > 0).all(axis=1)
    valid = complete & positive & ~closed
    gap = prices.index.to_series().diff().dt.days
    acceptable = valid & valid.shift(1, fill_value=False) & gap.between(1, 7)
    result = prices.pct_change(fill_method=None).loc[acceptable]
    if result.empty or not np.isfinite(result.to_numpy()).all() or (result <= -1).any().any():
        raise ValueError("No valid return panel or invalid returns")
    counts = {
        "provider_union_dates": len(prices), "complete_dates": int(complete.sum()),
        "zero_volume_or_incomplete_dates": int((~(complete & positive)).sum()),
        "known_closure_dates_in_period": int(closed.sum()),
        "eligible_return_rows": len(result),
        "excluded_candidate_pairs": len(prices) - 1 - len(result),
        "large_asset_moves_abs_gt_25pct": int((result.abs() > .25).sum().sum()),
        "first_return_date": result.index[0].date().isoformat(),
        "last_return_date": result.index[-1].date().isoformat(),
    }
    return result, counts


def load_research_panel(root: Path, coverage: Path, start="2016-01-01"):
    audit = json.loads(coverage.read_text(encoding="utf-8"))
    by_id = {r["asset_id"]: r for r in audit["instruments"]}
    rows = [by_id[k] for k in ASSETS]
    if any(r["status"] != "schema_validated" or not r["has_ten_year_span"] or
           r["known_boundary_date"] for r in rows):
        raise ValueError("Research universe gate failed")
    frames = {r["asset_id"]: snapshot_frame(root, r) for r in rows}
    returns, counts = aligned_returns(frames, start)
    return rows, frames, returns, counts


def save_local_database(path: Path, schema: Path, rows, frames, returns):
    """Replace this dedicated research database atomically, never mix snapshots."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    if temporary.exists():
        temporary.unlink()
    try:
        with sqlite3.connect(temporary) as db:
            db.executescript(schema.read_text(encoding="utf-8"))
            db.executemany("INSERT INTO instruments VALUES (?,?,?)",
                           [(r["asset_id"], r["provider_symbol"], r["snapshot_sha256"]) for r in rows])
            for asset, f in frames.items():
                db.executemany("INSERT INTO observations VALUES (?,?,?,?)",
                               [(asset, d.date().isoformat(), float(p), float(v))
                                for d, p, v in zip(f.index, f.adjusted_close, f.volume)])
            db.executemany("INSERT INTO research_returns VALUES (?,?,?)",
                           [(asset, d.date().isoformat(), float(returns.at[d, asset]))
                            for d in returns.index for asset in returns.columns])
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()
