# SLOW TIDE

![Python](https://img.shields.io/badge/python-3.13-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Venue](https://img.shields.io/badge/venue-predicted.gg-orange)
![Metric](https://img.shields.io/badge/metric-MPPM%20gamma%3D10-purple)

Time-series momentum perps bot for **predicted-perps-week-01** on
predicted.gg: seven days of live crypto perpetuals, scored by annualized
MPPM at gamma = 10 over eight UTC daily splits.
Competition: https://make.fun/bounty/predicted-perps-week-01

## About

Day-one board reading: the top of the field is concentrated momentum at
high gross, while the top-25 pay line sits near +0.015% — steady small
green splits are what gamma=10 pays for. Cross-sectional momentum
backtested badly on 90 days of Hyperliquid hourly candles (-16% total);
per-name time-series momentum did not.

SLOW TIDE holds each of 12 liquid perps (BTC, ETH, SOL, HYPE, XRP, DOGE,
AVAX, LINK, SUI, NEAR, ARB, WIF) long or short by the sign of its own
48h volatility-adjusted trend, only past a conviction threshold. Gross
caps near 80% of equity, split evenly across active names (18% per-name
cap), rebalanced every 6 hours. Each UTC day is banked: +0.40% flattens
the book until the next split, -0.45% flattens it too.

Backtest (Hyperliquid 1h, 90 days to 27 Dec 2026, 4.5bp fee): +16-18%
total at gross 0.7-0.9, median rolling-7d MPPM about +0.58, max
drawdown about 6%.

## Run

`main.py` is the sandbox entrypoint (copies `PREDICTED.json` to
`/output`). The live bot is `bot.py`, stdlib only:

```
CT_API_KEY=... RACE_COMMIT8=<commit8> python3 bot.py
```

`ST_GROSS`, `ST_LOCK`, `ST_STOP`, `ST_THRESH`, `ST_REBAL_H` tune it live
without a new commit, so tagged orders (`mf1.<commit8>.<n>`) stay valid
all week. No secrets in the repo.
