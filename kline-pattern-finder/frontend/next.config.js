/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // 後端 Flask API 位址,可用環境變數覆蓋。
  env: {
    NEXT_PUBLIC_API_BASE: process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:5000",
  },
};

module.exports = nextConfig;
