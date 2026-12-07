"""README header figure: decomposition of the market maker's profit in November 2026.

Reads video/cumulative.npz (written by video/prepare.py) and report/data/markout.dat (written by analysis.py).
"""
import numpy as np
import matplotlib.pyplot as plt

BG, TEXT, GRID = "#0b1a33", "#e6ecf5", "#2a3b5c"
GREEN, PINK, ORANGE, WHITE = "#3cc49a", "#e0559b", "#f0a33c", "#ffffff"

c = np.load("video/cumulative.npz")
m = np.genfromtxt("report/data/markout.dat", names=True)

plt.rcParams.update({"font.size": 11, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": TEXT, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.6, 1]})
fig.patch.set_facecolor(BG)
for a in (a1, a2):
    a.set_facecolor(BG)
    a.grid(color=GRID, lw=0.6)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)

a1.plot(c["day"], c["E"], color=GREEN, lw=2.2, label="spread captured")
a1.plot(c["day"], c["A"], color=PINK, lw=2.2, label="adverse selection (10 s)")
a1.plot(c["day"], c["S"], color=ORANGE, lw=1.6, label="inventory risk")
a1.plot(c["day"], c["gross"], color=WHITE, lw=2.6, label="gross profit")
a1.axhline(0, color=TEXT, lw=0.8)
a1.set_xlabel("day of November 2026")
a1.set_ylabel("cumulative profit ($)")
a1.set_title("Profit decomposition, BTC/USDT, half-spread 2 bp", color=TEXT, loc="left")
a1.legend(frameon=False, loc="lower left")

x = np.arange(len(m["h"]))
for col, lab, colour in (("d1", "half-spread 1 bp", GREEN), ("d2", "2 bp", WHITE), ("d5", "5 bp", PINK)):
    a2.plot(x, m[col], "o-", color=colour, lw=1.8, ms=4, label=lab)
a2.set_xticks(x, [f"{h:g}" for h in m["h"]])
a2.axhline(0, color=TEXT, lw=0.8, ls="--")
a2.set_xlabel("seconds after the fill")
a2.set_ylabel("mean profit per fill (bp)")
a2.set_title("What a fill is worth afterwards", color=TEXT, loc="left")
a2.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.06, 0.97))

fig.tight_layout()
fig.savefig("figures/profit_decomposition.png", dpi=150, facecolor=BG)
