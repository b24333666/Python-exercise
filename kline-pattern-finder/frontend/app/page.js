"use client";

import { useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { analyze, getOhlc, getHits, getPatterns, findSimilar } from "@/lib/api";

// lightweight-charts 只能在瀏覽器端載入
const CandleChart = dynamic(() => import("@/components/CandleChart"), { ssr: false });
const CompareGrid = dynamic(() => import("@/components/CompareGrid"), { ssr: false });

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

  const [simLoading, setSimLoading] = useState(false);
  const [similar, setSimilar] = useState(null); // {target, ranked, universe_size}
  const [analyzedSymbol, setAnalyzedSymbol] = useState("");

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
      setAnalyzedSymbol(sym);
      setSimilar(null);
      await loadSymbol(sym);
    } catch (err) {
      setError(err.message || "分析失敗");
      setSummary(null);
    } finally {
      setLoading(false);
    }
  }

  async function onFindSimilar() {
    const sym = analyzedSymbol || symbol.trim();
    if (!sym) return;
    setSimLoading(true);
    setError("");
    try {
      const r = await findSimilar(sym, { period, top: 3 });
      setSimilar(r);
    } catch (err) {
      setError(err.message || "相似度查詢失敗");
      setSimilar(null);
    } finally {
      setSimLoading(false);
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

      {analyzedSymbol && (
        <section className="panel similar-panel">
          <div className="sim-head">
            <h2>相似股票比較</h2>
            <button type="button" onClick={onFindSimilar} disabled={simLoading}>
              {simLoading ? "搜尋中…" : "找相似股(量/MA/EMA/K線綜合)"}
            </button>
          </div>
          <p className="hint">
            以收盤價、交易量、MA、EMA 四項各自正規化後的相關度加權平均排序,
            從候選股池找出最相似的前 3 名。
          </p>

          {similar && (
            <>
              <div className="sim-meta">
                目標 <strong>{similar.target}</strong>｜候選股池 {similar.universe_size} 檔
                {similar.downloaded_failed?.length
                  ? `｜${similar.downloaded_failed.length} 檔下載失敗`
                  : ""}
              </div>
              {similar.ranked?.length ? (
                <>
                  <div className="rank-list">
                    {similar.ranked.map((r, i) => (
                      <div className="rank-row" key={r.symbol}>
                        <span className="rank-no">#{i + 1}</span>
                        <span className="rank-sym">{r.symbol}</span>
                        <span className="rank-score">{r.percent}%</span>
                        <span className="rank-bd">
                          價 {r.breakdown.price} · 量 {r.breakdown.volume} · MA{" "}
                          {r.breakdown.ma} · EMA {r.breakdown.ema}
                        </span>
                      </div>
                    ))}
                  </div>
                  <p className="hint">
                    下方 4 張線圖:目標股 + 前 3 名相似股,每張可各自切換
                    <b> 日 / 週 / 月 </b>時間單位比較。
                  </p>
                  <CompareGrid target={similar.target} ranked={similar.ranked} />
                </>
              ) : (
                <div className="empty">找不到足夠相似的股票(候選股池資料不足)。</div>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
