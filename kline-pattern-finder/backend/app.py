"""K線型態查詢系統 —— Flask REST API。

啟動:
    cd backend && python app.py     # 預設 http://127.0.0.1:5000

端點:
    GET  /api/health                     健康檢查
    GET  /api/patterns                   列出支援的所有型態(鍵/中文名/方向)
    POST /api/analyze  {symbol,period,interval}
                                         下載 K 線、偵測型態、存入 SQLite
    GET  /api/ohlc?symbol=AAPL           取回已存的 K 線(供前端畫圖)
    GET  /api/hits?symbol=&pattern=      查詢命中的型態(可依股票或型態過濾)
    GET  /api/symbols                    已分析過的股票清單
"""

from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS

import db
import data
import indicators as ind
import patterns as pat

app = Flask(__name__)
CORS(app)  # 允許 Next.js 前端 (localhost:3000) 跨來源呼叫


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "K線型態查詢系統"})


@app.get("/api/patterns")
def list_patterns():
    return jsonify([
        {"key": k, "label": meta[0], "direction": meta[1]}
        for k, meta in pat.PATTERN_META.items()
    ])


@app.post("/api/analyze")
def analyze():
    body = request.get_json(silent=True) or {}
    symbol = (body.get("symbol") or "").strip()
    if not symbol:
        return jsonify({"error": "缺少 symbol"}), 400
    period = body.get("period", "6mo")
    interval = body.get("interval", "1d")
    try:
        summary = data.analyze_and_store(symbol, period=period, interval=interval)
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:  # yfinance / 網路錯誤
        return jsonify({"error": f"下載失敗:{e}"}), 502
    return jsonify(summary)


@app.get("/api/ohlc")
def get_ohlc():
    symbol = (request.args.get("symbol") or "").strip()
    if not symbol:
        return jsonify({"error": "缺少 symbol"}), 400
    return jsonify(db.load_ohlc(symbol))


@app.get("/api/hits")
def get_hits():
    symbol = (request.args.get("symbol") or "").strip() or None
    pattern = (request.args.get("pattern") or "").strip() or None
    return jsonify(db.load_patterns(symbol=symbol, pattern=pattern))


@app.get("/api/symbols")
def get_symbols():
    return jsonify(db.list_symbols())


@app.post("/api/similar")
def similar():
    """找出與目標股票四項(收盤/量/MA/EMA)綜合最相似的前 N 檔。"""
    body = request.get_json(silent=True) or {}
    symbol = (body.get("symbol") or "").strip()
    if not symbol:
        return jsonify({"error": "缺少 symbol"}), 400
    period = body.get("period", "6mo")
    top = int(body.get("top", 3))
    limit = int(body.get("limit", 60))
    weights = body.get("weights")  # {price,volume,ma,ema} 選填
    download = bool(body.get("download_universe", True))
    try:
        result = data.find_similar(symbol, period=period, top=top,
                                   weights=weights, limit=limit,
                                   download_universe=download)
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"相似度查詢失敗:{e}"}), 502
    return jsonify(result)


@app.get("/api/series")
def series():
    """線圖用序列:close / MA / EMA / volume,可選時間單位與均線視窗。

    query: symbol, unit(1d|1wk|1mo), ma, ema
    """
    symbol = (request.args.get("symbol") or "").strip()
    if not symbol:
        return jsonify({"error": "缺少 symbol"}), 400
    unit = request.args.get("unit", "1d")
    if unit not in ind.UNIT_RULE:
        return jsonify({"error": f"不支援的時間單位:{unit}"}), 400
    ma_window = int(request.args.get("ma", 20))
    ema_window = int(request.args.get("ema", 20))
    rows = db.load_ohlc(symbol)
    if not rows:
        return jsonify({"error": f"查無資料:{symbol}(請先分析)"}), 404
    return jsonify({
        "symbol": symbol,
        "unit": unit,
        "ma_window": ma_window,
        "ema_window": ema_window,
        "series": ind.build_series(rows, unit=unit,
                                   ma_window=ma_window, ema_window=ema_window),
    })


if __name__ == "__main__":
    db.init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
