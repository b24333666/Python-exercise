"""相似度計算。

比較「目標股票」與「候選股票」在四個維度上的相似程度:
    收盤價(K線走勢)、交易量、MA、EMA

做法:
1. 兩檔股票依「共同日期」對齊(inner join),取最近 `window` 個交易日。
2. 每個維度各自算 Pearson 相關係數(相關係數對縮放/位移不敏感,
   等同先正規化再比對,故不同價位的股票也能公平比較)。
3. 四項相關度加權平均成總分(預設等權)。

相關係數落在 [-1, 1];回傳時另附 0–100 的百分制方便顯示。
"""

from __future__ import annotations

import numpy as np

import indicators as ind

DEFAULT_WEIGHTS = {"price": 0.4, "volume": 0.2, "ma": 0.2, "ema": 0.2}
MIN_OVERLAP = 20  # 共同交易日太少就不比


def _corr(a, b):
    """兩序列的 Pearson 相關;變異數為 0 或長度不足時回傳 0。"""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if len(a) < 3 or len(b) < 3:
        return 0.0
    if np.std(a) == 0 or np.std(b) == 0:
        return 0.0
    c = np.corrcoef(a, b)[0, 1]
    return 0.0 if np.isnan(c) else float(c)


def _feature_frame(rows, ma_window=20, ema_window=20):
    """把 ohlc rows 轉成含 close/volume/ma/ema 的 DataFrame(日期為索引)。"""
    df = ind.rows_to_df(rows)
    if df.empty:
        return df
    close = df["close"].astype(float)
    df = df.assign(
        _close=close,
        _volume=df["volume"].astype(float),
        _ma=ind.sma(close, ma_window),
        _ema=ind.ema(close, ema_window),
    )
    return df[["_close", "_volume", "_ma", "_ema"]]


def compare(target_rows, cand_rows, weights=None, window=120,
            ma_window=20, ema_window=20):
    """回傳 dict:total(-1~1)、percent(0~100)、breakdown(各維度相關度)。

    比不出來(重疊不足)時 total 為 None。
    """
    weights = {**DEFAULT_WEIGHTS, **(weights or {})}
    tf = _feature_frame(target_rows, ma_window, ema_window)
    cf = _feature_frame(cand_rows, ma_window, ema_window)
    if tf.empty or cf.empty:
        return {"total": None, "percent": None, "breakdown": {}}

    joined = tf.join(cf, how="inner", lsuffix="_t", rsuffix="_c")
    joined = joined.dropna().tail(window)
    if len(joined) < MIN_OVERLAP:
        return {"total": None, "percent": None, "breakdown": {},
                "overlap": len(joined)}

    breakdown = {
        "price": _corr(joined["_close_t"], joined["_close_c"]),
        "volume": _corr(joined["_volume_t"], joined["_volume_c"]),
        "ma": _corr(joined["_ma_t"], joined["_ma_c"]),
        "ema": _corr(joined["_ema_t"], joined["_ema_c"]),
    }
    total = sum(weights[k] * breakdown[k] for k in breakdown)
    return {
        "total": round(total, 4),
        "percent": round((total + 1) / 2 * 100, 1),  # [-1,1] -> [0,100]
        "breakdown": {k: round(v, 4) for k, v in breakdown.items()},
        "overlap": int(len(joined)),
    }


def rank_similar(target_symbol, target_rows, candidates, top=3,
                 weights=None, window=120, ma_window=20, ema_window=20):
    """candidates: dict[symbol -> ohlc rows]。回傳依相似度由高到低排序的清單。"""
    scored = []
    for sym, rows in candidates.items():
        if sym == target_symbol or not rows:
            continue
        res = compare(target_rows, rows, weights=weights, window=window,
                      ma_window=ma_window, ema_window=ema_window)
        if res["total"] is None:
            continue
        scored.append({
            "symbol": sym,
            "score": res["total"],
            "percent": res["percent"],
            "breakdown": res["breakdown"],
            "overlap": res.get("overlap"),
        })
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top] if top else scored
