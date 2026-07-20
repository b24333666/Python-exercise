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


if __name__ == "__main__":
    db.init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
