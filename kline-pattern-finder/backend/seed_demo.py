"""離線示範資料 (offline demo seed)。

當環境無法連到 Yahoo(例如網路政策封鎖)時,用這支程式產生一段
確定性的合成 K 線,走與正式流程「完全相同」的偵測 + 寫入路徑,
讓前端 / API 在沒有網路時也能展示。

用法:
    cd backend && python seed_demo.py [SYMBOL]   # 預設 DEMO
"""

from __future__ import annotations

import math
import sys

import pandas as pd

import db
import patterns as pat


def synth_ohlc(n=120, seed=42):
    """用固定亂數種子產生擬真的 OHLC(確定性、可重現)。"""
    import numpy as np
    rng = np.random.default_rng(seed)
    price = 100.0
    rows = []
    start = pd.Timestamp("2024-01-01")
    d = start
    for _ in range(n):
        # 帶輕微趨勢與波動的隨機漫步
        drift = 0.15 * math.sin(len(rows) / 9.0)
        change = rng.normal(drift, 1.6)
        open_ = price
        close = max(1.0, open_ + change)
        high = max(open_, close) + abs(rng.normal(0, 0.9))
        low = min(open_, close) - abs(rng.normal(0, 0.9))
        vol = int(abs(rng.normal(1_000_000, 300_000)))
        rows.append((d.strftime("%Y-%m-%d"), open_, high, low, close, vol))
        price = close
        d += pd.Timedelta(days=1)
    return pd.DataFrame(rows, columns=["Date", "Open", "High", "Low", "Close", "Volume"])


def seed(symbol="DEMO"):
    df = synth_ohlc()
    ohlc_rows = [
        {"date": r.Date, "open": float(r.Open), "high": float(r.High),
         "low": float(r.Low), "close": float(r.Close), "volume": int(r.Volume)}
        for r in df.itertuples(index=False)
    ]
    hits = pat.detect_patterns(df)
    pattern_rows = []
    for h in hits:
        date = df["Date"].iloc[h["index"]]
        for key in h["patterns"]:
            pattern_rows.append({
                "date": date, "pattern": key,
                "label": pat.pattern_label(key),
                "direction": pat.pattern_direction(key),
            })
    db.init_db()
    db.save_ohlc(symbol, ohlc_rows)
    db.save_patterns(symbol, pattern_rows)
    print(f"seeded {symbol}: {len(ohlc_rows)} K 棒, {len(pattern_rows)} 型態命中")


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else "DEMO")
