// 與 Flask 後端溝通的小工具。
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:5000";

async function jsonOrThrow(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `請求失敗 (${res.status})`);
  }
  return data;
}

export async function analyze(symbol, period = "6mo", interval = "1d") {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol, period, interval }),
  });
  return jsonOrThrow(res);
}

export async function getOhlc(symbol) {
  const res = await fetch(`${API_BASE}/api/ohlc?symbol=${encodeURIComponent(symbol)}`);
  return jsonOrThrow(res);
}

export async function getHits(symbol, pattern) {
  const params = new URLSearchParams();
  if (symbol) params.set("symbol", symbol);
  if (pattern) params.set("pattern", pattern);
  const res = await fetch(`${API_BASE}/api/hits?${params.toString()}`);
  return jsonOrThrow(res);
}

export async function getPatterns() {
  const res = await fetch(`${API_BASE}/api/patterns`);
  return jsonOrThrow(res);
}

export async function getSymbols() {
  const res = await fetch(`${API_BASE}/api/symbols`);
  return jsonOrThrow(res);
}
