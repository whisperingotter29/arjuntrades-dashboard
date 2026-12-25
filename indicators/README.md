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

**Limitation:** this script estimates delta from intrabar candles, not from bid/ask prints, so values differ from ATAS, Sierra Chart or Bookmap. (The DeepCharts-style script below uses real footprint data.)

---

# DeepCharts-style Orderflow (`deepcharts_orderflow.pine` + `deepcharts_volume.pine`)

This recreates the layout from Elder Santis's reel "Best orderflow settings using deepcharts". The defaults are the settings shown in the video.

| DeepCharts indicator | Reel setting | Pine version |
|---|---|---|
| Deep Print | Type Delta, Mode Profile, Bar Relative, back opacity 70, tick grouping 1 | Bid × ask numbers per price row. Each row is shaded green or purple by its delta relative to the bar's largest row delta. The bar's POC is outlined. |
| Imbalance Tracker | Diagonal, 300 %, min delta 0, include zero off, 3 consecutive | Ask or bid numbers are highlighted where they meet the imbalance rule. Three or more stacked imbalances draw a zone that extends right until price trades back through it. |
| Big Trades | Aggregate trades, manual filter min 150 / max 0, circle, SD 2.5, opacity 10–40, cyan ask / magenta bid | Circles are sized by standard deviation, cyan for ask and magenta for bid. |
| On Candle Stats | Total volume + delta | Total volume and delta are shown under each bar (green positive, red negative). |
| Volume (Chart Area 2) | — | `deepcharts_volume.pine`, a separate pane. |
| Depth of Market | Font 10, show sum 12 | **Not possible**: Pine has no order-book data. |

**Requirements:** a TradingView plan that has footprint data (`request.footprint`) and seconds timeframes, which are Premium-tier features at the time of writing.

**Known approximations:**
- Big Trades treat each 1-second bar as one aggregated trade. Pine has no tick-by-tick trade data.
- The footprint draws only on the last *Bars to draw* bars, because TradingView allows at most 500 boxes.
