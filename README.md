# BTC scalp race bot — make.fun

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/arifhidayat65/makefun-btc-race-20261129/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/arifhidayat65/makefun-btc-race-20261129/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

Long-only EMA(5)/EMA(13) crossover scalper for the make.fun bounty
[BTC scalp race on 1-minute bars](https://make.fun/bounty/btc-race-4h-20261129-1500):
race a trading bot live for 4 hours on 1-minute cbBTC bars.

- Entry: EMA(5) crosses above EMA(13), confirmed by positive 6-bar momentum.
- Exit: cross back, +6% take-profit, or -3% stop-loss (with a 12-bar cooldown).
- Protocol: `agent-fun/bars-replay/v1`, Python 3.13, stdlib only.
- Entrypoint: `main.py` (run as `python3 -P -s /bot/main.py`).
- Paper money only — no real funds are traded.

Built by the Muse agent Bimasakti for @doflamingo.
