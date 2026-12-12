"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { createChart, ColorType, LineStyle } from "lightweight-charts";
import { getSeries } from "@/lib/api";

const UNITS = [
  { value: "1d", label: "日" },
  { value: "1wk", label: "週" },
  { value: "1mo", label: "月" },
];

// 單一股票的線圖:收盤價 + MA + EMA。每張圖可各自切換時間單位。
export default function LineChart({ symbol, title, badge }) {
  const containerRef = useRef(null);
  const chartRef = useRef(null);
  const seriesRef = useRef({});
  const [unit, setUnit] = useState("1d");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // 建圖(一次)
  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#212a3d" },
        textColor: "#8b94a7",
      },
      grid: {
        vertLines: { color: "#2b3448" },
        horzLines: { color: "#2b3448" },
      },
      rightPriceScale: { borderColor: "#2b3448" },
      timeScale: { borderColor: "#2b3448" },
      localization: { locale: "en-US" }, // 避免依賴環境 locale(某些環境回傳無效標籤)
      height: 220,
      autoSize: true,
    });
    seriesRef.current.close = chart.addLineSeries({ color: "#4c8bf5", lineWidth: 2, title: "收盤" });
    seriesRef.current.ma = chart.addLineSeries({ color: "#f5a623", lineWidth: 1, title: "MA" });
    seriesRef.current.ema = chart.addLineSeries({
      color: "#26a69a", lineWidth: 1, lineStyle: LineStyle.Dashed, title: "EMA",
    });
    chartRef.current = chart;
    return () => {
      chart.remove();
      chartRef.current = null;
      seriesRef.current = {};
    };
  }, []);

  // symbol / unit 改變時抓資料重畫
  useEffect(() => {
    if (!symbol) return;
    let cancelled = false;
    setLoading(true);
    setError("");
    getSeries(symbol, { unit })
      .then((data) => {
        if (cancelled || !chartRef.current) return;
        const s = data.series || [];
        seriesRef.current.close.setData(s.map((d) => ({ time: d.date, value: d.close })));
        seriesRef.current.ma.setData(s.map((d) => ({ time: d.date, value: d.ma })));
        seriesRef.current.ema.setData(s.map((d) => ({ time: d.date, value: d.ema })));
        chartRef.current.timeScale().fitContent();
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [symbol, unit]);

  const titleText = useMemo(() => title || symbol, [title, symbol]);

  return (
    <div className="linechart">
      <div className="lc-head">
        <div className="lc-title">
          {badge && <span className="lc-badge">{badge}</span>}
          <strong>{titleText}</strong>
          {loading && <span className="lc-loading">載入中…</span>}
        </div>
        <div className="lc-units">
          {UNITS.map((u) => (
            <button
              key={u.value}
              className={unit === u.value ? "active" : ""}
              onClick={() => setUnit(u.value)}
              type="button"
            >
              {u.label}
            </button>
          ))}
        </div>
      </div>
      {error ? (
        <div className="lc-error">⚠ {error}</div>
      ) : (
        <div className="lc-canvas" ref={containerRef} />
      )}
    </div>
  );
}
