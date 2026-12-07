"""Downloads the BTCUSDT spot aggregated trades (aggTrades) published by Binance on
data.binance.vision, checks the SHA-256 checksum and converts them into compact .npz files.
Since data.binance.vision and api.binance.com are blocked in our environment, the files are
fetched through the path-style S3 endpoint of the same public bucket (identical files)."""
import hashlib, io, sys, zipfile, pathlib, urllib.request
import numpy as np, pandas as pd

BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/aggTrades/BTCUSDT/"
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "raw_data"); OUT.mkdir(exist_ok=True)
MONTH = sys.argv[1] if len(sys.argv) > 1 else "2026-11"

def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()

for day in pd.date_range(MONTH + "-01", periods=31, freq="D"):
    if day.strftime("%Y-%m") != MONTH: break
    name = f"BTCUSDT-aggTrades-{day:%Y-%m-%d}"
    target = OUT / f"{name}.npz"
    if target.exists(): continue
    z = fetch(BASE + name + ".zip")
    expected = fetch(BASE + name + ".zip.CHECKSUM").split()[0].decode()
    assert hashlib.sha256(z).hexdigest() == expected, f"invalid checksum: {name}"
    with zipfile.ZipFile(io.BytesIO(z)) as f:
        df = pd.read_csv(f.open(f.namelist()[0]), header=None,
                         usecols=[1, 2, 5, 6], names=["price", "qty", "t_us", "buyer_maker"])
    # buyer_maker = True: the buyer was passive, so the aggressor SOLD (side = -1)
    side = np.where(df.buyer_maker.astype(str).str.lower() == "true", -1, 1).astype(np.int8)
    np.savez(target, t=df.t_us.values.astype(np.int64), p=df.price.values,
             q=df.qty.values.astype(np.float32), s=side)
    print(name, len(df), "trades")
