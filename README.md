# Crypto Trading Bot

**Market making on BTC/USDT: how much does making a market really earn?**
Market finance · microstructure · high-frequency backtest · Python, NumPy, pandas, Numba, Manim

![Decomposition of the market maker's profit in November 2026](figures/profit_decomposition.png)

📄 [PDF report (7 pages)](crypto_trading_bot_report.pdf) · 🎬 [Explainer video (5 min 43)](video/market_making_video.mp4)

French version of this project: [bot-trading-crypto](https://github.com/Ashraf-Parasha/bot-trading-crypto)

## Problem statement

A market maker continuously displays a bid and an ask, and captures the spread between the two. On paper,
this is an almost mechanical income. **How much does the captured spread really earn, and how much do
inventory risk and adverse selection cost?**

## One-line answer

Over the whole of November 2026, the bot captures **$13,791 of spread**, but **adverse selection takes back
$22,400**: each fill loses about 1.3 basis points ten seconds later, whatever the quoted spread. Gross profit
is **−1.22 bp of volume**, and clearly negative after fees.

## Data and sources

- **Every BTC/USDT spot trade on Binance in November 2026**: 33.8 million aggregated trades from Binance's
  official public archive (`data.binance.vision`), read through the S3 address of the same bucket, with the
  SHA-256 checksum verified for each of the 30 files.
- Simulation only: no account, no API key, no real order.

## Method

1. **Simulated bot**: a bid and an ask of 0.01 BTC around the mid price, recomputed every second, inventory
   capped at ±0.1 BTC, one-second latency; an order is filled only if the market trades through its price.
2. **Exact profit decomposition**: `Π = Σ sᵢ xᵢ (m_T − pᵢ)` splits into spread captured (mᵢ − pᵢ),
   adverse selection (m_{t+τ} − mᵢ) and inventory risk (m_T − m_{t+τ}).
3. **Sweep** of the half-spread from 0.5 to 10 bp, and markout curves (mean profit of a fill from 0 to 300 s after).
4. **Inventory management**: both prices skewed with inventory (a simplified linear version of the
   Avellaneda and Stoikov, 2008, model).
5. **Binance fees** subtracted at the end (VIP, BNB, standard).

## Results

Half-spread 2 bp, 0.01 BTC per order, inventory capped at 0.1 BTC, 1 s latency:

| Component | November 2026 |
|---|---|
| Spread captured | +$13,791 |
| Adverse selection (10 s) | −$22,400 |
| Inventory risk | +$220 |
| **Gross profit** | **−$8,390 (−1.22 bp of volume)** |
| Net, BNB fees 7.5 bp | −$60,084 |

Widening the spread does not save the bot: with a wide spread, the only fills left are those where the price
makes a large jump, the worst ones. Inventory management cuts inventory risk by 30% but not the loss.

## Limitations

- No full order book: the mid price is rebuilt from the trades.
- Conservative execution rule and one-second latency, that of an individual, not of a co-located professional.
- A single month, in a sharp decline, and a single pair.
- No fee rebates and no queue priority at the best price, which professional market makers enjoy.

## Reproduce

```bash
pip install -r requirements.txt
mkdir -p tables
python download.py 2026-11 raw_data     # 30 official files (about 680 MB once converted), SHA-256 checked
python market_making.py raw_data         # simulations, about 30 s (writes tables/)
python analysis.py                       # report tables, results.json
python figure_readme.py                  # figure of this README
cd report && pdflatex report.tex && pdflatex report.tex
```

Video (optional, Manim):

```bash
cd video
python prepare.py ../tables/run_2_0.npz   # 10-minute excerpt and monthly cumulative sums
manim -r 1920,1080 --fps 30 -o market_making_en scene_market_making.py Video
python music.py 345                        # soundtrack synthesised with NumPy -> music.wav
ffmpeg -i media/videos/scene_market_making/1080p30/market_making_en.mp4 -i music.wav \
       -c:v copy -c:a aac -shortest market_making_video.mp4
```

## Repository structure

| File | Role |
|---|---|
| `download.py` | Download of the Binance archive and checksum verification |
| `market_making.py` | Backtest engine (Numba), half-spread grid, inventory management |
| `analysis.py` | Profit decomposition, markouts, report tables |
| `figure_readme.py` | Header figure of this README |
| `results.json` | Key results of the simulations |
| `tables/grid.csv` | Full results grid |
| `video/` | Explainer video, its scene and its soundtrack |
| `report/` | LaTeX source of the report and the data of its figures |
| `crypto_trading_bot_report.pdf` | 7-page report |

---

Bilal Ashraf · Master's Degree in Mathematical Engineering, Université Côte d'Azur
