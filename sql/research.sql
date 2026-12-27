-- Local research database. Prices and return rows are never committed.
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS instruments (
    asset_id TEXT PRIMARY KEY, symbol TEXT NOT NULL, snapshot_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS observations (
    asset_id TEXT NOT NULL REFERENCES instruments(asset_id),
    observed_date TEXT NOT NULL,
    adjusted_close REAL NOT NULL CHECK(adjusted_close > 0),
    volume REAL NOT NULL CHECK(volume >= 0),
    PRIMARY KEY (asset_id, observed_date)
);
CREATE TABLE IF NOT EXISTS research_returns (
    asset_id TEXT NOT NULL REFERENCES instruments(asset_id),
    observed_date TEXT NOT NULL,
    simple_return REAL NOT NULL CHECK(simple_return > -1),
    PRIMARY KEY (asset_id, observed_date)
);
