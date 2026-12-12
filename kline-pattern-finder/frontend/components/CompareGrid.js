"use client";

import dynamic from "next/dynamic";

const LineChart = dynamic(() => import("@/components/LineChart"), { ssr: false });

// 4 圖比較:目標股 + 前 3 名相似股;每張圖時間單位可各自調整。
export default function CompareGrid({ target, ranked }) {
  if (!target) return null;
  const top3 = (ranked || []).slice(0, 3);

  return (
    <div className="compare-grid">
      <LineChart symbol={target} title={target} badge="目標" />
      {top3.map((r, i) => (
        <LineChart
          key={r.symbol}
          symbol={r.symbol}
          title={`${r.symbol} · 相似度 ${r.percent}%`}
          badge={`#${i + 1}`}
        />
      ))}
      {top3.length < 3 &&
        Array.from({ length: 3 - top3.length }).map((_, i) => (
          <div className="linechart empty-chart" key={`ph-${i}`}>
            <div className="empty">相似股不足</div>
          </div>
        ))}
    </div>
  );
}
