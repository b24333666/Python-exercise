"""技術指標與時間單位重取樣 (MA / EMA / resample)。

所有函式都以「已存的日 K」為輸入,對應 SQLite 的 ohlc 表:
    list[dict] with date/open/high/low/close/volume  (date 為 'YYYY-MM-DD')

時間單位切換(日/週/月)以重取樣日資料達成,不需重新下載,方便離線比較。
"""

from __future__ import annotations

import pandas as pd

# 前端可選的時間單位 -> pandas resample 規則
UNIT_RULE = {
    "1d": None,     # 原始日資料,不重取樣
    "1wk": "W",     # 週
    "1mo": "ME",    # 月(月底)
}


def rows_to_df(rows):
    """ohlc rows -> 以日期為索引、排序好的 DataFrame。"""
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").set_index("date")
    return df


def resample(df, unit="1d"):
    """把日 K 重取樣到指定時間單位。unit ∈ UNIT_RULE。"""
    rule = UNIT_RULE.get(unit)
    if rule is None or df.empty:
        return df
    agg = {"open": "first", "high": "max", "low": "min",
           "close": "last", "volume": "sum"}
    out = df.resample(rule).agg(agg).dropna(subset=["close"])
    return out


def sma(series, window):
    return series.rolling(window=window, min_periods=1).mean()


def ema(series, window):
    return series.ewm(span=window, adjust=False).mean()


def build_series(rows, unit="1d", ma_window=20, ema_window=20):
    """回傳供線圖使用的序列:每個時間點的 close / ma / ema / volume。

    回傳 list[dict]: {date, close, ma, ema, volume}
    """
    df = rows_to_df(rows)
    if df.empty:
        return []
    df = resample(df, unit)
    if df.empty:
        return []
    close = df["close"].astype(float)
    ma = sma(close, ma_window)
    ema_s = ema(close, ema_window)
    out = []
    for date, c, m, e, v in zip(
        df.index, close, ma, ema_s, df["volume"].astype(float)
    ):
        out.append({
            "date": date.strftime("%Y-%m-%d"),
            "close": round(float(c), 4),
            "ma": round(float(m), 4),
            "ema": round(float(e), 4),
            "volume": float(v),
        })
    return out
