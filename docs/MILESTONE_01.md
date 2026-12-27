# Milestone 01 — Data contracts and financial mathematics

## Business task

A risk analyst needs the price history of each instrument before estimating the distribution of portfolio losses. Data ingestion and numerical modelling are separate responsibilities. Neither a successful download nor agreement between two implementations establishes the validity of a risk model.

## Data contract

The configuration deliberately distinguishes an internal asset ID from a provider's ticker. A ticker can change or be reused. Fifteen equity candidates and one index are recorded; only NBG currently has a provider page identified. Listing and identifier continuity must still be independently reviewed. A current candidate universe is not a point-in-time historical universe and is subject to survivorship/selection bias.

A daily observation records session date, open/high/low/close, adjusted close, traded volume, and corporate action fields. The basic validator rejects empty data, missing/duplicate columns, invalid timestamps, non-finite numerics, non-positive prices, inconsistent OHLC ranges, fractional/negative volume and negative corporate action values. It intentionally does not repair prices or invent observations. A valid row is not a complete calendar check; price gaps may span multiple sessions, holidays, closures or suspensions. Corporate action history and provider adjustment policy need review.

Unadjusted provider close and separately supplied adjusted close are retained. The provider may already apply split adjustments to historical OHLC; do not assume Close is a contemporaneously executable price. Adjusted close is a candidate for corporate-action-aware return estimation, not a live execution price or guaranteed total-return series. Exact trade P&L should use actual prices, quantities, dividends, split changes, cash flows, fees and currency conversion as appropriate.

The acquisition adapter calls the provider only when explicitly requested. It writes no successful snapshot if identity or validation fails. A local manifest records the requested interval, actual coverage, source and checksums to support reproducibility. Raw/snapshot data is excluded from Git by design.

## OCaml: price returns and P&L

For consecutive strictly positive prices, simple return is

```
r_t = P_t / P_(t-1) - 1
```

and log return is

```
g_t = ln(P_t) - ln(P_(t-1))
```

Simple returns combine across assets using beginning-of-period portfolio weights. Log returns add over time for one asset with positive prices; a weighted sum of asset log returns is not, in general, the actual portfolio log return. For price-return-only P&L of a constant quantity q:

```
PnL = q * (P_final - P_initial)
```

The first OCaml module uses pure functions, float operators, labelled arguments for quantity/price, and pattern matching on a price list. The tail-recursive loop visits each adjacent pair exactly once and reverses the accumulator to preserve order. It rejects non-finite or non-positive prices, fewer than two observations, or negative quantities. The scope is a constant long-only quantity, without dividends, transaction costs or cash flows. A zero terminal price (total loss) is outside this initial positive-price contract.

## C++: deterministic scenarios

For current exposures x_i in EUR and a vector of assumed one-period simple return shocks s_i:

```
Scenario PnL = sum_i x_i * s_i
Scenario loss = -Scenario PnL
```

The C++20 function accepts aligned non-empty spans, validates each term and computes a dot product. The batch wrapper repeats it for each scenario and reserves the output capacity. Complexity is O(number of assets * number of scenarios). This is a linear equity scenario P&L, not a Monte Carlo simulation, a risk forecast or a measure of derivatives risk. It assumes fixed long-only exposures and no fees or additional cash flows, with shocks not below -100%. The vectorized Python reference and native bindings will come later. Faster execution must be demonstrated by profiling and comparable benchmarks, not assumed.

### Hand calculation (synthetic exercise)

A portfolio has 1,000 shares priced at EUR 10, 2,000 shares priced at EUR 3 and 500 shares priced at EUR 15. End prices are EUR 9.80, 3.15 and 14.20. Initial exposures are EUR 10,000, 6,000 and 7,500. Calculate each simple return, each P&L and total portfolio P&L. Show that the same total follows from the C++ scenario formula. Divide the total P&L by the beginning portfolio value to obtain its simple return.

All numbers in this exercise and the automated tests are invented for learning and deterministic numerical checks.

## Verification gates

- Run Python offline tests (validation failures, normalized dates, mocked snapshots and checksums). The mock is never used by the production adapter.
- Build and execute C++ and OCaml checks with their own compilers.
- Retrieve a real snapshot for the first asset locally, inspect the manifest and verify the actual market coverage before calculating returns.
- Inspect the development branch/PR and only merge after review. A passing test suite is not proof of data correctness, live provider availability, risk-model validity or performance gains.

## Sources

- Yahoo Finance, National Bank of Greece (ETE.AT) history: https://finance.yahoo.com/quote/ETE.AT/history/
- yfinance documentation, use limitations and API: https://ranaroussi.github.io/yfinance/index.html
- yfinance daily history options (inclusive start, exclusive end): https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html
