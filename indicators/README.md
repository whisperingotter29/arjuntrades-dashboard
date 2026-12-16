# Orderflow Toolkit (TradingView / Pine v6)

`orderflow_toolkit.pine` is a TradingView approximation of the orderflow tools in the ProfitPro reel ("How to use these orderflow tools").

**Install:** TradingView → Pine Editor → paste the file → *Add to chart*. Built for intraday charts (1–15m).

| Tool | What it shows |
|---|---|
| Delta / CVD | Buy vs. sell volume per bar, estimated from lower-timeframe bars. CVD resets each period. |
| Volume profile | Developing and prior-period POC, VAH and VAL. A histogram right of price splits each row into buy and sell volume. |
| VWAP | VWAP anchored to the period, with ±1σ and ±2σ bands. |
| Absorption ◆ | A high-volume bar where aggressive selling (or buying) fails to move price. |
| CVD divergence | Price makes a new swing high or low but cumulative delta does not. Marked `pivot length` bars late. |
| BUY / SELL | Absorption or a strong delta bar reacting at a key level (prior POC/VAH/VAL, VWAP or its bands). Draws a stop and a target. |

Alerts: OF BUY/SELL, absorption, CVD divergence.

**Limitation:** Pine has no tick or footprint data. Delta is estimated from intrabar candles, not from bid/ask prints, so values differ from ATAS, Sierra Chart or Bookmap.
