"""Metadata report checks using explicitly synthetic temporary data."""
import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from athex_risk.data_report import render_report, summarize_snapshot, tenth_anniversary


def test_tenth_anniversary():
    assert tenth_anniversary(date(2016, 2, 29)) == date(2026, 2, 28)
    assert tenth_anniversary(date(2010, 1, 4)) == date(2020, 1, 4)


def test_metadata_only_coverage_and_integrity(tmp_path: Path):
    # Synthetic rows include an intentional date during a known closure.
    asset = {"id": "test", "name": "Synthetic", "kind": "equity", "provider_symbol": "TEST",
             "known_boundary": {"date": "2015-08-03"}}
    start, end = date(2015, 6, 26), date(2015, 8, 5)
    frame = pd.DataFrame({"date": ["2015-06-26", "2015-06-29", "2015-08-03"],
                          "volume": [20, 0, 30], "close": [123456, 123456, 123457]})
    for name in ("history.csv", "prices.csv"):
        frame.to_csv(tmp_path / name, index=False)
    manifest = {"asset_id": "test", "provider_symbol": "TEST",
                "requested_start_inclusive": start.isoformat(), "requested_end_exclusive": end.isoformat(),
                "first_session": "2015-06-26", "last_session": "2015-08-03", "observations": 3,
                "retrieved_at_utc": "fixture", "provider_library_version": "fixture",
                "sha256": {name: hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
                           for name in ("history.csv", "prices.csv")}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    report = summarize_snapshot(asset, tmp_path, start, end)
    assert report["known_closure_rows"] == 1
    assert report["rows_outside_known_closure"] == 2
    assert report["observations_before_known_boundary"] == 2
    assert report["max_calendar_gap_days"] == 35
    assert report["zero_volume_rows"] == 1
    assert not report["model_ready"]
    assert not report["has_ten_year_span"]
    rendered = render_report([report], start, end, "fixture")
    assert "123456" not in rendered and "123457" not in rendered
    assert "Known closure rows" in rendered
    (tmp_path / "prices.csv").write_text("tampered")
    with pytest.raises(ValueError, match="checksum"):
        summarize_snapshot(asset, tmp_path, start, end)
