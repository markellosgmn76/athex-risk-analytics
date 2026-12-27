"""Synthetic fixtures only. No test calls a market data provider."""
import hashlib
import json
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from datetime import date
from pathlib import Path

import pandas as pd

from athex_risk.market_data import collect, resolve_asset, validate_history


def fixture():
    index = pd.DatetimeIndex(["2024-01-02", "2024-01-03"], tz="Europe/Athens")
    return pd.DataFrame({
        "Open": [10, 11], "High": [11, 12], "Low": [9, 10],
        "Close": [10, 11], "Adj Close": [9.5, 10.45],
        "Volume": [100, 200], "Dividends": [0, 0], "Stock Splits": [0, 0],
    }, index=index)


class MarketDataTest(unittest.TestCase):
    def validate(self, frame):
        return validate_history(frame, date(2024, 1, 1), date(2024, 1, 4))

    def test_valid_history(self):
        clean = self.validate(fixture())
        self.assertEqual(list(clean.index), [date(2024, 1, 2), date(2024, 1, 3)])
        self.assertEqual(clean["adjusted_close"].tolist(), [9.5, 10.45])

    def test_invalid_history(self):
        frames = [fixture().iloc[:0], fixture().drop(columns="Adj Close"),
                  pd.concat([fixture(), fixture()]), fixture().iloc[::-1],
                  fixture().assign(Close=[10, 0]), fixture().assign(Volume=[100, 1.5]),
                  fixture().assign(High=[8, 12]), fixture().assign(Close=[10, float("nan")]),
                  fixture().set_axis(pd.DatetimeIndex(["2024-01-02", "2024-01-03"])),
                  fixture().set_axis(pd.DatetimeIndex(["2024-01-02", "2024-01-04"], tz="Europe/Athens"))]
        for i, frame in enumerate(frames):
            with self.subTest(case=i), self.assertRaises(ValueError):
                self.validate(frame)

    def test_snapshot_and_identity_gate_with_mock_provider(self):
        # The provider is mocked; all observations stay in a temporary directory.
        ticker = SimpleNamespace(
            history=lambda **kwargs: fixture(),
            history_metadata={
                "symbol": "ETE.AT", "currency": "EUR",
                "exchangeTimezoneName": "Europe/Athens", "exchangeName": "ATH",
                "instrumentType": "EQUITY",
            },
        )
        provider = SimpleNamespace(Ticker=lambda symbol: ticker, __version__="test-fixture")
        asset = resolve_asset("nbg", Path("config/assets.json"))
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"yfinance": provider}):
            root = Path(tmp)
            snapshot = collect(asset, date(2024, 1, 1), date(2024, 1, 4), root)
            manifest = json.loads((snapshot / "manifest.json").read_text())
            self.assertEqual(manifest["observations"], 2)
            self.assertEqual(manifest["provider_library_version"], "test-fixture")
            for name, digest in manifest["sha256"].items():
                self.assertEqual(hashlib.sha256((snapshot / name).read_bytes()).hexdigest(), digest)
            ticker.history_metadata["currency"] = "USD"
            with self.assertRaises(ValueError):
                collect(asset, date(2024, 1, 1), date(2024, 1, 4), root)
            self.assertEqual(len(list((root / "nbg").iterdir())), 1)

    def test_mapping_gate(self):
        path = Path("config/assets.json")
        self.assertEqual(resolve_asset("nbg", path)["provider_symbol"], "ETE.AT")
        self.assertEqual(resolve_asset("eurobank", path)["provider_symbol"], "EUROB.AT")
        with tempfile.TemporaryDirectory() as tmp:
            pending = Path(tmp) / "assets.json"
            pending.write_text(json.dumps([{"id":"test","mapping_status":"pending","provider_symbol":None}]))
            with self.assertRaises(ValueError):
                resolve_asset("test", pending)


if __name__ == "__main__":
    unittest.main()
