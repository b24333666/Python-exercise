import "./globals.css";

export const metadata = {
  title: "K線型態查詢系統",
  description: "用 yfinance 抓取 K 線,辨識蠟燭圖型態,並以圖表呈現查詢結果。",
};

export default function RootLayout({ children }) {
  return (
    <html lang="zh-Hant">
      <body>{children}</body>
    </html>
  );
}
