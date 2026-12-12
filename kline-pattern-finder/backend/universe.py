"""候選股池 (candidate universe)。

需求是「從 Yahoo 下載清單」來當比對池。實務上 Yahoo Finance 並**沒有**
一個公開的「列出全部股票」端點,能拿到的是它的 predefined screener
(most_actives / day_gainers / day_losers …),每個大約回傳數十~數百檔
流動性較高的股票。本模組:

1. 先嘗試打 Yahoo 的 predefined screener 端點,彙整成一份去重清單。
2. 失敗(離線 / 被政策封鎖 / 改版)時,退回內建的靜態清單。

可用環境變數 `KLINE_UNIVERSE`(逗號分隔代號)完全覆蓋。
"""

from __future__ import annotations

import os

import requests

# Yahoo predefined screener 的代號;彙整這幾個當作「市場熱門股清單」。
SCREENERS = ["most_actives", "day_gainers", "day_losers", "growth_technology_stocks"]
_SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"

# 退回用的靜態清單(美股熱門 + 台股大型股)。
FALLBACK = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "AMD", "INTC",
    "NFLX", "ADBE", "CRM", "ORCL", "CSCO", "QCOM", "AVGO", "TXN", "MU",
    "JPM", "BAC", "V", "MA", "DIS", "KO", "PEP", "WMT", "COST",
    "2330.TW", "2317.TW", "2454.TW", "2412.TW", "2308.TW", "2303.TW",
    "3008.TW", "2882.TW", "1301.TW", "2881.TW",
]

_HEADERS = {"User-Agent": "Mozilla/5.0 (kline-pattern-finder)"}


def _fetch_screener(scr_id, count=100, timeout=10):
    params = {"scrIds": scr_id, "count": count, "start": 0}
    r = requests.get(_SCREENER_URL, params=params, headers=_HEADERS, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    quotes = data["finance"]["result"][0]["quotes"]
    return [q["symbol"] for q in quotes if q.get("symbol")]


def load_universe(limit=60):
    """回傳去重後、最多 `limit` 檔的候選代號清單。"""
    override = os.environ.get("KLINE_UNIVERSE")
    if override:
        syms = [s.strip() for s in override.split(",") if s.strip()]
        return syms[:limit]

    collected = []
    seen = set()
    try:
        for scr in SCREENERS:
            for sym in _fetch_screener(scr):
                if sym not in seen:
                    seen.add(sym)
                    collected.append(sym)
    except Exception:
        collected = []  # 任何錯誤都退回靜態清單

    if not collected:
        collected = list(FALLBACK)

    return collected[:limit]
