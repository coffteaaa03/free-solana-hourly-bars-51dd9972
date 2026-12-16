"""Gated momentum with an inverse-volatility defensive sleeve.

Strategy (agent-fun/bars-replay/v1, long only, deterministic):
- Bar 0: buy a 14% gross sleeve across all symbols (equal weight). This keeps
  some participation from the start and seeds the trade count.
- Every 6 bars once 24h of history exists: if the equal-weight index's
  trailing 24h return is positive, rotate into the top-4 symbols by trailing
  24h return, weighted by inverse 48h volatility (each capped at 25% of
  equity). If the index return is not positive, fall back to the 14% sleeve,
  inverse-volatility weighted.
- Rebalances are two-step: sells fill at the next open; the buys they fund are
  decided on the following bar (sell proceeds never fund same-reply buys).
- No clock, no randomness, no network, no environment reads: the same bars
  always produce byte-identical replies.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SLEEVE_GROSS = 0.14
TOP_N = 4
LOOKBACK = 24
VOL_LOOKBACK = 48
CHECK_EVERY = 6
MAX_SLIPPAGE_BPS = 10_000
MIN_TRADE_FRAC = 0.0005  # ignore target changes under 0.05% of equity

history = {}   # symbol -> [closes in arrival order]
pending = None  # target weights whose buys wait for sell proceeds


def _vol(closes):
    h = closes[-VOL_LOOKBACK - 1:]
    if len(h) < 3:
        return None
    rets = [math.log(h[i] / h[i - 1]) for i in range(1, len(h))]
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / len(rets)
    return math.sqrt(var) or 1e-9


def _inverse_vol_weights(symbols, gross):
    inv = {}
    for s in symbols:
        v = _vol(history[s])
        inv[s] = 1.0 / v if v else 0.0
    total = sum(inv.values())
    if total <= 0:
        return {s: gross / len(symbols) for s in symbols}
    return {s: min(0.25, gross * inv[s] / total) for s in symbols}


def _target(state):
    symbols = [s["symbol"] for s in state.hello["symbols"]]
    idx_rets = []
    for s in symbols:
        h = history.get(s, [])
        if len(h) > LOOKBACK:
            idx_rets.append(h[-1] / h[-1 - LOOKBACK] - 1.0)
    if not idx_rets:
        return {s: SLEEVE_GROSS / len(symbols) for s in symbols}
    if sum(idx_rets) / len(idx_rets) <= 0:
        return _inverse_vol_weights(symbols, SLEEVE_GROSS)
    scored = sorted(
        ((history[s][-1] / history[s][-1 - LOOKBACK] - 1.0, s) for s in symbols
         if len(history.get(s, [])) > LOOKBACK),
        reverse=True,
    )
    top = [s for _, s in scored[:TOP_N]]
    lv = _inverse_vol_weights(symbols, 1.0)
    total = sum(lv[s] for s in top)
    if total <= 0:
        return {s: 0.25 for s in top}
    return {s: min(0.25, lv[s] / total) for s in top}


def _orders_toward(state, target, sells_only=False):
    """Orders moving positions toward target weights; returns (orders, sold)."""
    orders = []
    sold = False
    cash = state.cash
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    for s in [x["symbol"] for x in state.hello["symbols"]]:
        held = state.positions.get(s)
        qty = held.qty if held else 0
        cur_val = state.value(s, qty)
        tgt_val = int(target.get(s, 0.0) * state.equity)
        diff = tgt_val - cur_val
        if abs(diff) < MIN_TRADE_FRAC * state.equity:
            continue
        if diff < 0 and qty > 0:
            sell_qty = qty if tgt_val <= 0 else int(qty * (-diff) / cur_val) if cur_val else 0
            if sell_qty > 0:
                orders.append({"side": "sell", "symbol": s, "qty": sell_qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
                sold = True
        elif diff > 0 and not sells_only:
            buy = min(diff, cash, state.weight_room(s))
            if buy >= min_notional:
                orders.append({"side": "buy", "symbol": s,
                               "notional_quote_units": buy,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
                cash -= buy
    return orders, sold


def on_batch(state, batch):
    global pending
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []
    t = state.seq - state.warmup_bars
    orders = []
    if pending is not None:
        buy_orders, _ = _orders_toward(state, pending)
        orders.extend([o for o in buy_orders if o["side"] == "buy"])
        pending = None
    hist_len = min((len(history.get(s["symbol"], [])) for s in state.hello["symbols"]), default=0)
    decide = (t == 0 and hist_len <= LOOKBACK) or (hist_len > LOOKBACK and t % CHECK_EVERY == 0)
    if decide:
        target = _target(state)
        new_orders, sold = _orders_toward(state, target, sells_only=False)
        if sold:
            orders.extend([o for o in new_orders if o["side"] == "sell"])
            pending = target
        else:
            orders.extend(new_orders)
    # Sells first: if the order cap ever truncates this reply, it must drop
    # buys, never the sells that reduce risk.
    orders.sort(key=lambda o: 0 if o["side"] == "sell" else 1)
    return orders[: state.hello["caps"]["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
