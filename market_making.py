"""Backtest of a market maker on Binance BTCUSDT spot trades.

The market maker continuously displays a buy order below the mid price and a sell order above it.
Its result is decomposed into: spread captured + adverse selection + inventory risk - fees.
Public data only, no real orders: this is a simulation.

Execution assumptions (all explicit, see the report):
  * mid price m = average of the last price paid by an aggressive buyer (~ best ask)
    and the last price obtained by an aggressive seller (~ best bid);
  * quotes recomputed every `step` microseconds (reaction latency), rounded to the cent
    (BTCUSDT tick size), bid rounded down, ask rounded up;
  * conservative rule: our bid is filled only if an aggressive seller trades STRICTLY below
    our price (the queue at our level is then necessarily exhausted); the optimistic rule
    also accepts trades AT our price, as if we were first in the queue;
  * filled quantity = min(remaining size of our order, trade quantity); no market impact.
"""
import glob, sys, numpy as np, pandas as pd
from numba import njit

SIZE, QMAX = 0.01, 0.10              # 0.01 BTC per order, inventory limited to ±0.1 BTC
SECOND = 1_000_000                   # Binance spot timestamps are in microseconds
TAU = 10                             # horizon (s) used to measure adverse selection
FEES = {"none": 0.0, "VIP 1 bp": 1e-4, "BNB 7.5 bp": 7.5e-4, "standard 10 bp": 1e-3}

def load(folder):
    d = [np.load(x) for x in sorted(glob.glob(f"{folder}/BTCUSDT-aggTrades-*.npz"))]
    return [np.concatenate([x[k] for x in d]) for k in "tpqs"]

@njit(cache=True)
def simulate(t, p, q, s, half_spread, skew, step=SECOND, optimistic=False):
    n = len(t); k_max = (t[-1] - t[0]) // SECOND + 2
    G = np.empty((k_max, 3))                         # every second: mid, inventory, cash
    F = np.empty((n // 4 + 1000, 5))                 # fills: t, sign, price, qty, quoted mid
    a_px = b_px = mq = p[0]; inv = cash = 0.0; nf = k = 0
    quote_t = t[0]; snap_t = t[0]; bid = ask = 0.0; left_b = left_a = 0.0
    for i in range(n):
        while snap_t <= t[i]:                        # portfolio snapshot every second
            G[k, 0], G[k, 1], G[k, 2] = 0.5 * (a_px + b_px), inv, cash; k += 1; snap_t += SECOND
        if quote_t <= t[i]:                          # new quote (latency = step)
            mq = 0.5 * (a_px + b_px)
            r = mq * (1.0 - skew * half_spread * inv / QMAX)       # skewed reservation price
            bid, ask = np.floor(r * (1 - half_spread) * 100) / 100, np.ceil(r * (1 + half_spread) * 100) / 100
            left_b = SIZE if inv + SIZE <= QMAX + 1e-9 else 0.0
            left_a = SIZE if inv - SIZE >= -QMAX - 1e-9 else 0.0
            quote_t = t[i] + step
        buy = s[i] < 0 and left_b > 0 and (p[i] < bid or (optimistic and p[i] <= bid))
        sell = s[i] > 0 and left_a > 0 and (p[i] > ask or (optimistic and p[i] >= ask))
        if buy or sell:
            sg = 1.0 if buy else -1.0; px = bid if buy else ask
            x = min(left_b if buy else left_a, q[i])
            if buy: left_b -= x
            else: left_a -= x
            inv += sg * x; cash -= sg * x * px
            F[nf, 0], F[nf, 1], F[nf, 2], F[nf, 3], F[nf, 4] = t[i], sg, px, x, mq; nf += 1
        if s[i] > 0: a_px = p[i]
        else: b_px = p[i]
    G[k, 0], G[k, 1], G[k, 2] = 0.5 * (a_px + b_px), inv, cash
    return G[:k + 1], F[:nf]

def decompose(t0, G, F):
    """Exact identity: gross PnL = spread captured + adverse selection + inventory risk."""
    mid, inv, cash = G.T
    gross_pnl = cash[-1] + inv[-1] * mid[-1]
    sg, px, qt, mq = F[:, 1], F[:, 2], F[:, 3], F[:, 4]
    spread = np.sum(sg * (mq - px) * qt)                         # quoted spread, at the quoted mid
    idx = np.minimum((F[:, 0] - t0) // SECOND + 1 + TAU, len(mid) - 1).astype(int)
    adverse = np.sum(sg * qt * (mid[idx] - mq))                  # move of the mid, quote -> +TAU s
    volume = np.sum(px * qt)
    return dict(fills=len(F), volume=volume, spread=spread, adverse=adverse,
                inventory_risk=gross_pnl - spread - adverse, gross=gross_pnl,
                mean_inventory=float(np.mean(np.abs(inv))),
                **{f"net {k}": gross_pnl - f * volume for k, f in FEES.items()})

if __name__ == "__main__":
    t, p, q, s = load(sys.argv[1] if len(sys.argv) > 1 else "raw_data")
    print(f"{len(t):,} trades, {pd.to_datetime(t[0], unit='us')} -> {pd.to_datetime(t[-1], unit='us')}")
    rows = []
    for skew in [0.0, 1.0]:                                       # without / with inventory management
        for bp in [0.5, 1, 2, 3, 5, 10]:
            G, F = simulate(t, p, q, s, bp * 1e-4, skew)
            rows.append(dict(half_spread_bp=bp, skew=skew, **decompose(t[0], G, F)))
            np.savez_compressed(f"tables/run_{bp}_{skew:.0f}.npz", t0=t[0], G=G, F=F)
    for step, opt in [(100_000, False), (5 * SECOND, False), (SECOND, True), (100_000, True)]:
        G, F = simulate(t, p, q, s, 2e-4, 0.0, step, opt)            # sensitivity to the assumptions
        rows.append(dict(half_spread_bp=2, skew=0.0, latency_s=step / SECOND, optimistic=opt,
                         **decompose(t[0], G, F)))
    res = pd.DataFrame(rows).fillna({"latency_s": 1.0, "optimistic": False})
    res.to_csv("tables/grid.csv", index=False)
    print(res.round(1).to_string())
