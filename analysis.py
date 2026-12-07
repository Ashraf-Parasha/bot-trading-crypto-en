"""Analysis of the simulations: adverse selection by horizon, effect of the trend, effect of
inventory management. Writes the tables used by pgfplots (report/data) and results.json."""
import json, numpy as np, pandas as pd
from market_making import SECOND, TAU

OUT = "report/data"
def run(bp, skew):
    z = np.load(f"tables/run_{bp}_{skew}.npz"); return int(z["t0"]), z["G"], z["F"]

grid = pd.read_csv("tables/grid.csv")
res = {"grid": grid.round(2).to_dict(orient="records")}

# 1) Markout at several horizons: how far has the mid moved against us after a fill?
H = [0, 1, 2, 5, 10, 20, 30, 60, 120, 300]
rows = []
for bp in [1, 2, 5]:
    t0, G, F = run(bp, 0); mid = G[:, 0]
    i0 = ((F[:, 0] - t0) // SECOND + 1).astype(int)
    for h in H:
        m_h = mid[np.minimum(i0 + h, len(mid) - 1)]
        rows.append(dict(bp=bp, h=h, gain_bp=1e4 * np.mean(F[:, 1] * (m_h - F[:, 2]) / F[:, 4])))
mo = pd.DataFrame(rows).pivot(index="h", columns="bp", values="gain_bp")
mo.columns = [f"d{c}" for c in mo.columns]; mo.to_csv(f"{OUT}/markout.dat", sep=" ")
res["mean_profit_per_fill_bp"] = mo.round(3).to_dict()

# 2) Hours ranked by trend (|hourly return|): decomposition of the gross profit
def hourly(bp, skew):
    t0, G, F = run(bp, skew); mid, inv, cash = G.T
    h_idx = np.arange(0, len(mid), 3600)
    equity = cash[h_idx] + inv[h_idx] * mid[h_idx]
    d = pd.DataFrame(dict(ret=np.diff(np.log(mid[h_idx])), gross=np.diff(equity)))
    hf = ((F[:, 0] - t0) // SECOND // 3600).astype(int)
    idx = np.minimum(((F[:, 0] - t0) // SECOND + 1 + TAU).astype(int), len(mid) - 1)
    e = pd.Series(F[:, 1] * (F[:, 4] - F[:, 2]) * F[:, 3]).groupby(hf).sum()
    a = pd.Series(F[:, 1] * F[:, 3] * (mid[idx] - F[:, 4])).groupby(hf).sum()
    d["spread"], d["adverse"] = e.reindex(d.index, fill_value=0), a.reindex(d.index, fill_value=0)
    d["inventory"] = d.gross - d.spread - d.adverse
    return d

trend = {}
for skew in [0, 1]:
    d = hourly(2, skew)
    d["bin"] = pd.qcut(d.ret.abs(), 5, labels=[1, 2, 3, 4, 5])
    g = d.groupby("bin", observed=True).agg(abs_ret_bp=("ret", lambda x: 1e4 * x.abs().mean()),
        spread=("spread", "mean"), adverse=("adverse", "mean"), inventory=("inventory", "mean"),
        gross=("gross", "mean"), std=("gross", "std"))
    g.to_csv(f"{OUT}/trend_{skew}.dat", sep=" ")
    trend[skew] = g; res[f"trend_skew_{skew}"] = g.round(3).reset_index().to_dict(orient="records")
    res[f"hourly_risk_skew_{skew}"] = dict(hourly_std=float(d.gross.std()),
        worst_hour=float(d.gross.min()), corr_gross_abs_ret=float(np.corrcoef(d.gross, d.ret.abs())[0, 1]))
    if skew == 0:                               # hour-by-hour scatter: signed return vs gross profit
        d[["ret", "gross"]].assign(ret=lambda x: 1e4 * x.ret).to_csv(f"{OUT}/hourly_scatter.dat", sep=" ", index=False)

# 3) Daily paths: BTC price and cumulative gross profit (2 bp, with and without skew)
traj = {}
for skew in [0, 1]:
    t0, G, F = run(2, skew); mid, inv, cash = G.T
    j = np.arange(0, len(mid), 6 * 3600)
    traj[f"gross{skew}"] = cash[j] + inv[j] * mid[j]
    traj[f"stock{skew}"] = inv[j]
traj["day"] = j / 86400; traj["price"] = mid[j]
pd.DataFrame(traj).to_csv(f"{OUT}/trajectory.dat", sep=" ", index=False)
res["btc_price"] = dict(start=float(mid[0]), end=float(mid[-1]), min=float(mid.min()), max=float(mid.max()))

# 4) Distribution of the inventory (in BTC) with and without inventory management
bins = np.linspace(-0.105, 0.105, 22)
hist = {"centre": 0.5 * (bins[1:] + bins[:-1])}
for skew in [0, 1]:
    st = run(2, skew)[1][:, 1]
    hist[f"share{skew}"] = np.histogram(st, bins)[0] / len(st) * 100
    res[f"inventory_skew_{skew}"] = dict(mean_abs=float(np.mean(np.abs(st))), share_at_limit=float(np.mean(np.abs(st) > 0.095)))
pd.DataFrame(hist).to_csv(f"{OUT}/inventory_hist.dat", sep=" ", index=False)

# 5) Main table of the report (per million dollars traded)
g0 = grid[(grid.latency_s == 1) & (~grid.optimistic)].copy()
for c in ["spread", "adverse", "inventory_risk", "gross"]:
    g0[c + "_bp"] = 1e4 * g0[c] / g0.volume
g0.to_csv(f"{OUT}/grid_bp.dat", sep=" ", index=False)
json.dump(res, open("results.json", "w"), ensure_ascii=False, indent=1, default=float)
print(mo.round(2)); print(trend[0].round(2)); print(trend[1].round(2))
print(g0[["half_spread_bp", "skew", "fills", "spread_bp", "adverse_bp", "inventory_risk_bp", "gross_bp"]].round(2))
print({k: v for k, v in res.items() if k.startswith(("hourly", "inventory", "btc"))})
