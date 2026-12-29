# Gamma Flow ML (Pine Script v6)

| Script | Shows |
|---|---|
| `gamma_flow_technicals.pine` | Call wall, put wall, gamma flip, EMAs and VWAP on price; volume flow, RSI and ML conviction in a pane; dashboard table |
| `gamma_flow_signals.pine` | BUY / SELL labels only |

Both contain the same engine, so with the same settings and pasted levels they give the same signals.

## Setup

1. TradingView > Pine Editor > paste a script > Save > Add to chart. Repeat for the other.
2. Get real gamma levels (Python 3.9+, no packages; on Windows also `pip install tzdata`):
   `python3 tools/gamma_levels.py SPX NDX NVDA`
3. Paste the whole output into **Gamma levels** in the settings of *both* scripts. ES, NQ, RTY, GC and CL charts use SPX, NDX, RUT, GLD and USO levels, rescaled.
4. Re-run and re-paste daily or more often. Snapshots expire after 4 days.

Alerts: create one on the script's "Buy" or "Sell" condition, "Once per bar close".

## Where the numbers come from

- **Levels, LIVE:** open interest and implied volatility from Cboe's 15-minute delayed chains, expiries within 45 days. Assumes dealers are long calls and short puts.
- **Levels, ESTIMATE:** without a snapshot, levels are guessed from volume at price. They are not options data. Pine has no feed for open interest or greeks.
- **Options flow:** call versus put volume weighted by delta. It does not know who was buying or selling.
- **Volume flow:** volume signed by where each bar closed in its range.
- **ML:** logistic regression that trains bar by bar on past data to predict direction 12 bars ahead. Each prediction is scored later, so the accuracy shown is out of sample. Signals appear at bar close and do not repaint.
- **Live levels and the model:** they block buys just under the call wall and sells just above the put wall straight away. Their model weights start at zero and only move as snapshots accumulate.

## Measured performance (December 2026, estimated levels, default settings)

SPY, ES, NQ, GC, CL, AAPL and NVDA on 5m, 1h and daily bars, before costs:

- Accuracy was below "always guess the more common direction" in **21 of 21** tests.
- 2,094 signals: **48.4%** were right 12 bars later, average move -0.05 ATR.

That is no edge. Live gamma levels have not been backtested, because no free history of them exists. Treat signals as experimental and watch "Accuracy vs baseline" in the dashboard before relying on them.

## Tests

`python3 -m unittest discover tests`
