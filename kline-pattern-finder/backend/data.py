"""資料抓取層:用 yfinance 下載 K 線,偵測型態,寫入 SQLite。"""

from __future__ import annotations

import pandas as pd
import yfinance as yf

import db
import patterns as pat
import similarity as sim
import universe as uni


def fetch_ohlc(symbol, period="6mo", interval="1d"):
    """用 yfinance 下載 OHLC,回傳整理後、依日期排序的 DataFrame。

    symbol 範例:'AAPL'(美股)、'2330.TW'(台積電,台股需加 .TW)。
    """
    ticker = yf.Ticker(symbol)
    df = ticker.history(period=period, interval=interval, auto_adjust=False)
    if df is None or df.empty:
        raise ValueError(f"查無資料:{symbol}(代號可能有誤,台股需加 .TW,如 2330.TW)")
    df = df.reset_index()
    # yfinance 的日期欄位可能叫 Date 或 Datetime
    date_col = "Date" if "Date" in df.columns else df.columns[0]
    df = df.rename(columns={date_col: "Date"})
    df = df[["Date", "Open", "High", "Low", "Close", "Volume"]].dropna()
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    df = df.sort_values("Date").reset_index(drop=True)
    return df


def analyze_and_store(symbol, period="6mo", interval="1d"):
    """下載 -> 偵測型態 -> 存入 SQLite。回傳摘要 dict。"""
    df = fetch_ohlc(symbol, period=period, interval=interval)

    ohlc_rows = [
        {
            "date": row.Date,
            "open": float(row.Open),
            "high": float(row.High),
            "low": float(row.Low),
            "close": float(row.Close),
            "volume": int(row.Volume) if pd.notna(row.Volume) else 0,
        }
        for row in df.itertuples(index=False)
    ]

    hits = pat.detect_patterns(df)
    pattern_rows = []
    for h in hits:
        date = df["Date"].iloc[h["index"]]
        for key in h["patterns"]:
            pattern_rows.append({
                "date": date,
                "pattern": key,
                "label": pat.pattern_label(key),
                "direction": pat.pattern_direction(key),
            })

    db.init_db()
    db.save_ohlc(symbol, ohlc_rows)
    db.save_patterns(symbol, pattern_rows)

    return {
        "symbol": symbol,
        "rows": len(ohlc_rows),
        "pattern_hits": len(pattern_rows),
        "start": df["Date"].iloc[0],
        "end": df["Date"].iloc[-1],
    }


def _store_ohlc_df(symbol, df):
    """把 fetch_ohlc 的 DataFrame 寫入 ohlc 表(不含型態)。"""
    rows = [
        {"date": r.Date, "open": float(r.Open), "high": float(r.High),
         "low": float(r.Low), "close": float(r.Close),
         "volume": int(r.Volume) if pd.notna(r.Volume) else 0}
        for r in df.itertuples(index=False)
    ]
    db.save_ohlc(symbol, rows)
    return rows


def ensure_universe_data(period="6mo", limit=60, force=False):
    """下載候選股池的日 K 並存進 SQLite(已存在且未 force 就略過)。

    回傳 (成功清單, 失敗清單)。
    """
    db.init_db()
    symbols = uni.load_universe(limit=limit)
    have = set(db.list_symbols())
    ok, failed = [], []
    for sym in symbols:
        if sym in have and not force:
            ok.append(sym)
            continue
        try:
            df = fetch_ohlc(sym, period=period)
            _store_ohlc_df(sym, df)
            ok.append(sym)
        except Exception:
            failed.append(sym)
    return ok, failed


def find_similar(symbol, period="6mo", top=3, weights=None,
                 limit=60, download_universe=True):
    """找出與 `symbol` 最相似的股票。

    1. 確保目標股票資料存在(必要時下載)。
    2. 確保候選股池資料存在(download_universe=True 時會嘗試下載)。
    3. 用 similarity.rank_similar 排序。

    回傳 dict:{target, ranked:[...], universe_size, downloaded_failed}
    """
    db.init_db()
    if not db.load_ohlc(symbol):
        analyze_and_store(symbol, period=period)

    failed = []
    if download_universe:
        _, failed = ensure_universe_data(period=period, limit=limit)

    target_rows = db.load_ohlc(symbol)
    candidates = {s: db.load_ohlc(s) for s in db.list_symbols() if s != symbol}
    ranked = sim.rank_similar(symbol, target_rows, candidates, top=top,
                              weights=weights)
    return {
        "target": symbol,
        "ranked": ranked,
        "universe_size": len(candidates),
        "downloaded_failed": failed,
    }
