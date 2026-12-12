"use client";

import { useEffect, useRef } from "react";
import { createChart, ColorType } from "lightweight-charts";

// 用 lightweight-charts 畫日 K 線,並在有型態命中的日期加上標記。
export default function CandleChart({ ohlc, hits }) {
  const containerRef = useRef(null);
  const chartRef = useRef(null);
  const seriesRef = useRef(null);

  // 建立圖表(只做一次)
  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#1a2130" },
        textColor: "#8b94a7",
      },
      grid: {
        vertLines: { color: "#232c3f" },
        horzLines: { color: "#232c3f" },
      },
      rightPriceScale: { borderColor: "#2b3448" },
      timeScale: { borderColor: "#2b3448" },
      localization: { locale: "en-US" }, // 避免依賴環境 locale(某些環境回傳無效標籤)
      autoSize: true,
    });
    const series = chart.addCandlestickSeries({
      upColor: "#26a69a",
      downColor: "#ef5350",
      borderVisible: false,
      wickUpColor: "#26a69a",
      wickDownColor: "#ef5350",
    });
    chartRef.current = chart;
    seriesRef.current = series;
    return () => {
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  // 資料更新時重畫
  useEffect(() => {
    const series = seriesRef.current;
    if (!series || !ohlc) return;
    series.setData(
      ohlc.map((d) => ({
        time: d.date,
        open: d.open,
        high: d.high,
        low: d.low,
        close: d.close,
      }))
    );

    // 型態命中 -> 圖上標記(看漲在下、看跌在上)
    const byDate = {};
    (hits || []).forEach((h) => {
      (byDate[h.date] = byDate[h.date] || []).push(h);
    });
    const markers = Object.keys(byDate)
      .sort()
      .map((date) => {
        const list = byDate[date];
        const bullish = list.some((x) => x.direction === "bullish");
        const bearish = list.some((x) => x.direction === "bearish");
        const dir = bullish && !bearish ? "bullish" : bearish && !bullish ? "bearish" : "neutral";
        return {
          time: date,
          position: dir === "bullish" ? "belowBar" : "aboveBar",
          color: dir === "bullish" ? "#26a69a" : dir === "bearish" ? "#ef5350" : "#8b94a7",
          shape: dir === "bullish" ? "arrowUp" : dir === "bearish" ? "arrowDown" : "circle",
          text: list.map((x) => x.label).join("、"),
        };
      });
    series.setMarkers(markers);
    if (chartRef.current) chartRef.current.timeScale().fitContent();
  }, [ohlc, hits]);

  return <div id="chart" ref={containerRef} />;
}
