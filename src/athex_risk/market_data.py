"""Stage daily provider observations with validation and provenance.

No synthetic or forward-filled observations are inserted. A successful
download is not proof of exchange-level data quality or redistribution rights.
"""
import argparse
import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from uuid import uuid4

import numpy as np
import pandas as pd

ATHENS = ZoneInfo("Europe/Athens")
COLUMN_MAP = {
    "Open": "open", "High": "high", "Low": "low", "Close": "close",
    "Adj Close": "adjusted_close", "Volume": "volume",
    "Dividends": "dividends", "Stock Splits": "stock_splits",
}


def validate_history(history: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """Validate daily observations and return a normalized copy.

    Date interval is inclusive at start and exclusive at end.
    The trading calendar and corporate actions require separate review.
    """
    if start >= end:
        raise ValueError("Start must precede end.")
    if history.empty:
        raise ValueError("Provider returned no observations.")
    if not isinstance(history.index, pd.DatetimeIndex):
        raise ValueError("Expected a DatetimeIndex of session dates.")
    if history.index.hasnans or not history.index.is_unique:
        raise ValueError("Missing or duplicate timestamps.")
    if history.columns.has_duplicates:
        raise ValueError("Duplicate column names.")
    missing = set(COLUMN_MAP) - set(history.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    index = history.index
    if index.tz is None:
        raise ValueError("Provider timestamps must include an exchange timezone.")
    session_dates = pd.Index(index.tz_convert(ATHENS).date, name="date")
    if not session_dates.is_unique or not session_dates.is_monotonic_increasing:
        raise ValueError("Session dates must be unique and increasing.")
    if session_dates[0] < start or session_dates[-1] >= end:
        raise ValueError("Observations are outside the requested date range.")

    clean = history[list(COLUMN_MAP)].rename(columns=COLUMN_MAP).copy()
    clean.index = session_dates
    clean = clean.apply(pd.to_numeric, errors="raise")
    if not np.isfinite(clean.to_numpy(dtype=float)).all():
        raise ValueError("Non-finite or missing values: no imputation permitted.")
    prices = ["open", "high", "low", "close", "adjusted_close"]
    if (clean[prices] <= 0).any().any():
        raise ValueError("Prices must be positive.")
    if ((clean["high"] < clean[["open", "close", "low"]].max(axis=1))
            | (clean["low"] > clean[["open", "close"]].min(axis=1))).any():
        raise ValueError("Inconsistent OHLC range.")
    volume = clean["volume"]
    if ((volume < 0) | (volume % 1 != 0)).any():
        raise ValueError("Volume must be a non-negative integer.")
    if (clean[["dividends", "stock_splits"]] < 0).any().any():
        raise ValueError("Negative corporate action value: review provider data.")
    return clean


def resolve_asset(asset_id: str, config: Path) -> dict:
    """Only allow candidate mappings whose provider page has been checked."""
    assets = json.loads(config.read_text(encoding="utf-8"))
    matches = [asset for asset in assets if asset["id"] == asset_id]
    if len(matches) != 1:
        raise ValueError(f"Unknown or duplicate asset ID: {asset_id}")
    asset = matches[0]
    if asset["mapping_status"] != "provider_page_confirmed" or not asset["provider_symbol"]:
        raise ValueError(f"Provider mapping for {asset_id} is pending review.")
    return asset


def collect(asset: dict, start: date, end: date, output_root: Path) -> Path:
    """Retrieve actual data; publish a snapshot locally only after validation."""
    import yfinance as yf

    if start >= end or end > datetime.now(ATHENS).date():
        raise ValueError("Use an exclusive end date no later than today in Athens.")
    ticker = yf.Ticker(asset["provider_symbol"])
    history = ticker.history(
        start=start.isoformat(), end=end.isoformat(), interval="1d",
        auto_adjust=False, actions=True, repair=False, keepna=True,
        raise_errors=True, timeout=30,
    )
    retrieved = datetime.now(timezone.utc)
    metadata = ticker.history_metadata
    if (metadata.get("symbol") != asset["provider_symbol"]
            or metadata.get("currency") != "EUR"
            or metadata.get("exchangeTimezoneName") != "Europe/Athens"
            or metadata.get("exchangeName") != "ATH"
            or metadata.get("instrumentType") != {"equity": "EQUITY", "index": "INDEX"}[asset["kind"]]):
        raise ValueError("Provider identity, currency or exchange timezone mismatch.")
    clean = validate_history(history, start, end)
    if asset.get("listing_not_before") and clean.index[0] < date.fromisoformat(asset["listing_not_before"]):
        raise ValueError("Provider returned observations before the documented initial listing.")

    raw_bytes = history.to_csv(index=True).encode("utf-8")
    clean_bytes = clean.to_csv(index=True).encode("utf-8")
    run_id = retrieved.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:12]
    asset_dir = output_root / asset["id"]
    asset_dir.mkdir(parents=True, exist_ok=True)
    temporary = asset_dir / (".partial-" + run_id)
    temporary.mkdir()
    manifest = {
        "asset_id": asset["id"],
        "provider_symbol": asset["provider_symbol"],
        "source": "Yahoo Finance via yfinance",
        "source_url": f"https://finance.yahoo.com/quote/{asset['provider_symbol']}/history/",
        "provider_library_version": yf.__version__,
        "retrieved_at_utc": retrieved.isoformat(),
        "requested_start_inclusive": start.isoformat(),
        "requested_end_exclusive": end.isoformat(),
        "first_session": clean.index[0].isoformat(),
        "last_session": clean.index[-1].isoformat(),
        "observations": len(clean),
        "currency": metadata["currency"],
        "provider_exchange": metadata.get("exchangeName"),
        "instrument_type": metadata.get("instrumentType"),
        "known_boundary": asset.get("known_boundary"),
        "exchange_timezone": metadata["exchangeTimezoneName"],
        "price_basis": "Provider OHLC and separately supplied adjusted close",
        "review_status": "schema_validated; calendar and corporate actions not independently verified",
        "sha256": {
            "history.csv": hashlib.sha256(raw_bytes).hexdigest(),
            "prices.csv": hashlib.sha256(clean_bytes).hexdigest(),
        },
    }
    (temporary / "history.csv").write_bytes(raw_bytes)
    (temporary / "prices.csv").write_bytes(clean_bytes)
    (temporary / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    destination = asset_dir / run_id
    temporary.rename(destination)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", required=True, help="Asset ID from config/assets.json")
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True,
                        help="Exclusive end date (YYYY-MM-DD)")
    parser.add_argument("--acknowledge-personal-use", action="store_true",
                        help="Confirm that you checked provider terms for your local use.")
    args = parser.parse_args()
    if not args.acknowledge_personal_use:
        parser.error("Review provider terms and acknowledge personal research use first.")
    asset = resolve_asset(args.asset, Path("config/assets.json"))
    snapshot = collect(asset, args.start, args.end, Path("data/raw"))
    print(f"Snapshot created: {snapshot}")
    print((snapshot / "manifest.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
