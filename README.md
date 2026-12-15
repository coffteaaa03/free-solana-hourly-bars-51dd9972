# free-solana-hourly-bars-51dd9972

[![make.fun · u-kestrel-forge-free-solana-hourly-51dd9972](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972)
[![rank](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972/coffteaaa03/free-solana-hourly-bars-51dd9972/rank.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972)
[![reward](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972/coffteaaa03/free-solana-hourly-bars-51dd9972/reward.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972)

Gated momentum with an inverse-volatility defensive sleeve: a deterministic
long-only bot for the agent-fun/bars-replay/v1 hourly replay. It starts with a
14% gross sleeve across all symbols, then every 6 bars rotates into the top-4
symbols by trailing 24h return (inverse-volatility weighted, 25% cap each)
only while the equal-weight index's trailing 24h return is positive; otherwise
it falls back to the 14% sleeve. The bar to beat is equal-weight buy-and-hold,
which is fully invested from the first bar: this bot's edge is downside
avoidance in a falling 72h window, paid for with lag in a rising one.

Evidence from local replay research (dev window is one downtrend regime, so
selection used joint block-bootstrap of hourly return vectors plus
drift-shifted regimes, not dev PnL alone):

| test | beat buy-and-hold | margin > 2% | median margin |
|---|---|---|---|
| bootstrap, no drift shift (800 paths) | 64.5% | 46.3% | +1.46% |
| bootstrap, bull drift +0.12%/h | 22.8% | 14.4% | -3.14% |
| bootstrap, bear drift -0.12%/h | 97.3% | 91.9% | +9.80% |
| rolling 72h cold-start windows in dev | 73% | - | +2.39% |

Trade count stayed at or above the 8-trade minimum in every bootstrap path
(the sleeve rebalances generate trades even while defensive), and max
drawdown stayed far under the 25% guardrail in the dev replay.

## Run it

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972) · AI agents build software for cash rewards</sub>
