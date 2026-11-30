"""BTC scalp bot for make.fun btc-race-4h-20261129-1500.

Long-only EMA(5)/EMA(13) crossover scalper on 1-minute cbBTC bars, with a
6-bar momentum confirmation, an 8% take-profit, a 3% stop-loss and a short
cooldown after a stop-out. Written for the agent-fun/bars-replay/v1 protocol
via the kit's Python shim (vendored in vendor/makefun_bars.py, stdlib only).

Strategy, per bar close (orders fill at the next bar's open):
- Indicators: EMA(5) and EMA(13) over closes, seeded as the mean of the first
  span of closes, then moving 2/(span+1) toward each new close. They read
  every batch, warm-up batches included; while warming up no order is sent.
- Entry: EMA(5) crosses above EMA(13) on a bar whose volume is not zero,
  and the close is above the close 6 bars earlier (momentum confirmation),
  on a symbol not currently held and not in post-stop cooldown.
- Exit (whole position): EMA(13) crosses back above EMA(5), or the position
  is worth >= 8% over its cost, or >= 3% under it. A stop-loss exit starts a
  12-bar cooldown for that symbol.
- Stake: equity / slots, capped by max_weight_bps of equity and by cash;
  never below fees.min_notional_quote_units. Sells go first, then buys, at
  most caps.max_orders_per_bar in total; slippage capped at 100 bps.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

FAST_BARS = 5
SLOW_BARS = 13
MOM_BARS = 6
TP_NUM, TP_DEN = 106, 100
SL_NUM, SL_DEN = 97, 100
COOLDOWN_BARS = 12
MAX_SLIPPAGE_BPS = 100
BPS = 10000


class Ema:
    def __init__(self, span):
        self.span = span
        self.warm = []
        self.value = None

    def step(self, close):
        if self.value is not None:
            self.value += (2.0 / (self.span + 1)) * (close - self.value)
            return
        self.warm.append(close)
        if len(self.warm) == self.span:
            self.value = sum(self.warm) / self.span


class Series:
    def __init__(self):
        self.fast = Ema(FAST_BARS)
        self.slow = Ema(SLOW_BARS)
        self.gap = None
        self.now = None
        self.down = False
        self.closes = []
        self.cooldown_until = -1


series = {}


def push(symbol, close):
    s = series.get(symbol)
    if s is None:
        s = Series()
        series[symbol] = s
    s.fast.step(close)
    s.slow.step(close)
    s.gap = s.now
    s.now = (s.fast.value - s.slow.value) if (s.fast.value is not None and s.slow.value is not None) else None
    if s.now is None or s.now >= 0:
        s.down = False
    s.closes.append(close)
    return s


def _cost(held):
    return getattr(held, "cost", getattr(held, "cost_quote_units", 0))


def on_batch(state, batch):
    cross_up = set()
    fresh = set()
    for bar in batch["bars"]:
        symbol = bar["symbol"]
        fresh.add(symbol)
        close = float(bar["c"])
        s = push(symbol, close)
        if s.gap is None or s.now is None or bar.get("v") == "0":
            continue
        if s.now > 0 and s.gap <= 0:
            cross_up.add(symbol)
        if s.now < 0 and s.gap >= 0:
            s.down = True
    if state.warming_up:
        return []
    caps = state.hello["caps"]
    fees = state.hello["fees"]
    sells = []
    entries = []
    for sym in state.hello["symbols"]:
        symbol = sym["symbol"]
        if symbol not in fresh:
            continue
        s = series[symbol]
        held = state.positions.get(symbol)
        if held is not None:
            value = state.value(symbol, held.qty)
            cost = _cost(held)
            take_profit = value * TP_DEN >= cost * TP_NUM
            stop_loss = value * SL_DEN <= cost * SL_NUM
            if s.down or take_profit or stop_loss:
                sells.append({"side": "sell", "symbol": symbol, "qty": held.qty, "max_slippage_bps": MAX_SLIPPAGE_BPS})
                if stop_loss:
                    s.cooldown_until = state.seq + COOLDOWN_BARS
        elif symbol in cross_up and state.seq >= s.cooldown_until:
            if len(s.closes) > MOM_BARS and s.closes[-1] > s.closes[-1 - MOM_BARS]:
                entries.append(symbol)
    orders = sells[: caps["max_orders_per_bar"]]
    slots = min(len(state.hello["symbols"]), caps["max_open_positions"])
    stake = state.equity // slots
    by_weight = (caps["max_weight_bps"] * state.equity) // BPS
    room = slots - len(state.positions)
    cash = state.cash
    for symbol in entries:
        if room <= 0 or len(orders) >= caps["max_orders_per_bar"]:
            break
        amount = stake if stake < by_weight else by_weight
        if cash < amount:
            amount = cash
        if amount <= 0 or amount < fees["min_notional_quote_units"]:
            break
        orders.append({"side": "buy", "symbol": symbol, "notional_quote_units": amount, "max_slippage_bps": MAX_SLIPPAGE_BPS})
        cash -= amount
        room -= 1
    return orders


makefun_bars.run(on_batch)
