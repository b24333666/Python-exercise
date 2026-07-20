"""資料抓取層:用 yfinance 下載 K 線,偵測型態,寫入 SQLite。"""

from __future__ import annotations

import pandas as pd
import yfinance as yf

import db
import patterns as pat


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
