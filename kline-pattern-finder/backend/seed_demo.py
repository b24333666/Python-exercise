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


def _store(symbol, df, with_patterns=True):
    ohlc_rows = [
        {"date": r.Date, "open": float(r.Open), "high": float(r.High),
         "low": float(r.Low), "close": float(r.Close), "volume": int(r.Volume)}
        for r in df.itertuples(index=False)
    ]
    db.init_db()
    db.save_ohlc(symbol, ohlc_rows)
    n_pat = 0
    if with_patterns:
        pattern_rows = []
        for h in pat.detect_patterns(df):
            date = df["Date"].iloc[h["index"]]
            for key in h["patterns"]:
                pattern_rows.append({
                    "date": date, "pattern": key,
                    "label": pat.pattern_label(key),
                    "direction": pat.pattern_direction(key),
                })
        db.save_patterns(symbol, pattern_rows)
        n_pat = len(pattern_rows)
    return len(ohlc_rows), n_pat


def seed(symbol="DEMO"):
    n, p = _store(symbol, synth_ohlc())
    print(f"seeded {symbol}: {n} K 棒, {p} 型態命中")


def _variant(base_seed, noise, drift_scale):
    """以固定種子產生一檔與 DEMO 具不同相似度的合成股。"""
    import numpy as np
    rng = np.random.default_rng(base_seed)
    price = 100.0
    rows = []
    d = pd.Timestamp("2024-01-01")
    for k in range(120):
        drift = drift_scale * math.sin(k / 9.0)
        change = rng.normal(drift, noise)
        open_ = price
        close = max(1.0, open_ + change)
        high = max(open_, close) + abs(rng.normal(0, 0.9))
        low = min(open_, close) - abs(rng.normal(0, 0.9))
        vol = int(abs(rng.normal(1_000_000, 300_000)))
        rows.append((d.strftime("%Y-%m-%d"), open_, high, low, close, vol))
        price = close
        d += pd.Timedelta(days=1)
    return pd.DataFrame(rows, columns=["Date", "Open", "High", "Low", "Close", "Volume"])


def seed_universe():
    """種入 DEMO + 一組合成候選股,讓相似度/四圖比較可離線展示。"""
    seed("DEMO")
    # 不同 (種子, 噪音, 趨勢幅度) -> 與 DEMO 相似度高低不一
    specs = {
        "SIMA": (43, 1.5, 0.16),   # 趨勢接近 DEMO,應排前面
        "SIMB": (44, 1.7, 0.14),
        "SIMC": (45, 1.6, 0.13),
        "MIDA": (60, 2.2, 0.05),
        "MIDB": (61, 2.0, 0.03),
        "LOWA": (99, 3.0, -0.10),  # 反向趨勢,應排後面
        "LOWB": (98, 3.2, -0.14),
        "FLAT": (12, 0.8, 0.00),
    }
    for sym, (s, noise, drift) in specs.items():
        n, p = _store(sym, _variant(s, noise, drift), with_patterns=False)
        print(f"seeded {sym}: {n} K 棒")
    print(f"universe ready: {len(specs) + 1} symbols (DEMO + {len(specs)})")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "DEMO"
    if arg in ("--universe", "universe"):
        seed_universe()
    else:
        seed(arg)
