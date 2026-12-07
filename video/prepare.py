"""Real 10-minute excerpt for the video: mid price second by second, 2 bp quotes
and fills of the naive market maker. Usage: python prepare.py ../tables/run_2_0.npz"""
import sys, numpy as np
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "../tables/run_2_0.npz")
G, F, t0 = z["G"], z["F"], int(z["t0"])
W, w = 600, 1465                                   # chosen 10-minute window: price clearly falling
mid = G[w * W:(w + 1) * W + 1, 0]; stock = G[w * W:(w + 1) * W + 1, 1]
sec = (F[:, 0] - t0) / 1e6 - w * W
k = (sec >= 0) & (sec < W)
np.savez("excerpt.npz", mid=mid, stock=stock, t=sec[k], sign=F[k, 1], price=F[k, 2], start=w * W)
print(len(mid), k.sum(), mid[0], mid[-1], stock[0], stock[-1])

# Monthly cumulative sums, every 6 hours: spread captured, adverse selection, inventory, gross profit
mid, st, ca = G.T
idx = np.minimum(((F[:, 0] - t0) // 1e6 + 11).astype(int), len(mid) - 1)
e = F[:, 1] * (F[:, 4] - F[:, 2]) * F[:, 3]; a = F[:, 1] * F[:, 3] * (mid[idx] - F[:, 4])
grid = np.arange(0, len(mid), 6 * 3600)
pos = np.searchsorted((F[:, 0] - t0) / 1e6, grid)
E = np.concatenate([[0], np.cumsum(e)])[pos]; A = np.concatenate([[0], np.cumsum(a)])[pos]
gross = ca[grid] + st[grid] * mid[grid]
np.savez("cumulative.npz", day=grid / 86400, E=E, A=A, S=gross - E - A, gross=gross, price=mid[grid])
print(E[-1], A[-1], gross[-1])
