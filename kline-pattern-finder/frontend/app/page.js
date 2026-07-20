"use client";

import { useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { analyze, getOhlc, getHits, getPatterns } from "@/lib/api";

// lightweight-charts 只能在瀏覽器端載入
const CandleChart = dynamic(() => import("@/components/CandleChart"), { ssr: false });

export default function Home() {
  const [symbol, setSymbol] = useState("AAPL");
  const [period, setPeriod] = useState("6mo");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [summary, setSummary] = useState(null);

  const [ohlc, setOhlc] = useState([]);
  const [hits, setHits] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [filter, setFilter] = useState(""); // 型態 key 過濾

  useEffect(() => {
    getPatterns().then(setPatterns).catch(() => {});
  }, []);

  async function loadSymbol(sym) {
    const [o, h] = await Promise.all([getOhlc(sym), getHits(sym)]);
    setOhlc(o);
    setHits(h);
  }

  async function onAnalyze(e) {
    e?.preventDefault();
    const sym = symbol.trim();
    if (!sym) return;
    setLoading(true);
    setError("");
    try {
      const s = await analyze(sym, period);
      setSummary(s);
      await loadSymbol(sym);
    } catch (err) {
      setError(err.message || "分析失敗");
      setSummary(null);
    } finally {
      setLoading(false);
    }
  }

  const filteredHits = useMemo(
    () => (filter ? hits.filter((h) => h.pattern === filter) : hits),
    [hits, filter]
  );

  return (
    <div className="container">
      <header>
        <h1>K線型態查詢系統</h1>
        <p>輸入股票代號,透過 yfinance 抓取日 K 線,自動辨識蠟燭圖型態並標記於圖表。</p>
      </header>

      <form className="controls" onSubmit={onAnalyze}>
        <div className="field">
          <label>股票代號</label>
          <input
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            placeholder="AAPL、2330.TW"
          />
        </div>
        <div className="field">
          <label>期間</label>
          <select value={period} onChange={(e) => setPeriod(e.target.value)}>
            <option value="1mo">1 個月</option>
            <option value="3mo">3 個月</option>
            <option value="6mo">6 個月</option>
            <option value="1y">1 年</option>
            <option value="2y">2 年</option>
          </select>
        </div>
        <div className="field">
          <label>型態過濾</label>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">全部型態</option>
            {patterns.map((p) => (
              <option key={p.key} value={p.key}>
                {p.label}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" disabled={loading}>
          {loading ? "分析中…" : "分析"}
        </button>
      </form>
      <p className="hint">
        台股代號需加 <code>.TW</code>(例:台積電 <code>2330.TW</code>);美股直接輸入(例:
        <code>AAPL</code>)。離線展示可用後端的 <code>seed_demo.py</code> 產生 <code>DEMO</code> 資料。
      </p>

      {error && <div className="error">⚠ {error}</div>}

      <div className="layout">
        <section className="panel">
          <h2>K 線圖</h2>
          {summary && (
            <div className="summary">
              {summary.symbol}｜{summary.start} ~ {summary.end}｜{summary.rows} 根 K 棒｜
              {summary.pattern_hits} 型態命中
            </div>
          )}
          {ohlc.length ? (
            <CandleChart ohlc={ohlc} hits={filteredHits} />
          ) : (
            <div className="empty">尚無資料,請先輸入代號並按「分析」。</div>
          )}
        </section>

        <section className="panel">
          <h2>型態命中 {filteredHits.length ? `(${filteredHits.length})` : ""}</h2>
          <div className="pattern-list">
            {filteredHits.length ? (
              filteredHits.map((h, i) => (
                <div className="pattern-row" key={`${h.date}-${h.pattern}-${i}`}>
                  <span className="date">{h.date}</span>
                  <span className={`tag ${h.direction}`}>{h.label}</span>
                </div>
              ))
            ) : (
              <div className="empty">無符合的型態。</div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
