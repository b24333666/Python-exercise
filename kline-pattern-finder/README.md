# K線型態查詢系統

輸入股票代號 → 用 **yfinance** 抓取日 K 線 → 自動辨識 **蠟燭圖型態** → 存入
**SQLite** → 由 **Flask** 提供 REST API → **Next.js** 前端以互動式 K 線圖呈現並標記型態。

```
kline-pattern-finder/
├── backend/            Flask API + yfinance + SQLite + 型態辨識引擎
│   ├── app.py          Flask 進入點與 REST 端點
│   ├── patterns.py     蠟燭圖型態辨識(29 種型態)
│   ├── data.py         yfinance 下載 → 偵測 → 寫入 SQLite
│   ├── db.py           SQLite schema 與存取
│   ├── seed_demo.py    離線示範資料(無網路時可用)
│   ├── requirements.txt
│   └── kline.db        (執行後自動產生)
└── frontend/           Next.js (App Router) 前端
    ├── app/            page.js / layout.js / globals.css
    ├── components/     CandleChart.js (lightweight-charts)
    └── lib/api.js      呼叫後端 API
```

## 快速開始

### 1. 後端 (Flask API,預設 http://127.0.0.1:5000)

```bash
cd backend
pip install -r requirements.txt
python app.py
```

> ⚠️ **注意路徑陰影**:本 repo 根目錄有一個 `six.py`,會蓋掉標準函式庫用到的
> `six` 套件。請務必**從 `backend/` 目錄內**執行,不要從 repo 根目錄執行。

沒有網路 / Yahoo 被擋時,可先灌入離線示範資料:

```bash
cd backend
python seed_demo.py DEMO      # 產生代號 DEMO 的合成 K 線與型態
```

### 2. 前端 (Next.js,預設 http://127.0.0.1:3000)

```bash
cd frontend
npm install
npm run dev
```

打開瀏覽器 → 輸入代號(美股如 `AAPL`;台股需加 `.TW`,如 `2330.TW`;離線用 `DEMO`)
→ 按「分析」。

若後端不在預設位址,設定環境變數:
`NEXT_PUBLIC_API_BASE=http://your-host:5000 npm run dev`

## REST API

| 方法 | 路徑 | 說明 |
|------|------|------|
| GET  | `/api/health` | 健康檢查 |
| GET  | `/api/patterns` | 列出支援的 29 種型態(key / 中文名 / 方向) |
| POST | `/api/analyze` | body `{symbol, period, interval}` → 下載、偵測、存入 SQLite |
| GET  | `/api/ohlc?symbol=AAPL` | 取回已存的 K 線 |
| GET  | `/api/hits?symbol=&pattern=` | 查詢命中的型態(可依股票 / 型態過濾) |
| GET  | `/api/symbols` | 已分析過的股票清單 |

`period` 可用 `1mo/3mo/6mo/1y/2y…`,`interval` 預設 `1d`(yfinance 格式)。

## 支援的型態(29 種)

- **單根**:十字星、蜻蜓十字、墓碑十字、長腳十字、錘子線、倒錘線、吊人線、
  射擊之星、紡錘線、光頭光腳陽/陰線
- **兩根**:看漲/看跌吞噬、看漲/看跌孕線、穿刺線、烏雲蓋頂、鑷底、鑷頂、
  看漲/看跌跳空
- **三根**:晨星、夜星、紅三兵、三隻烏鴉、三內升/降、三外升/降

型態辨識以**相對比例**(實體 / 影線 / 全距)判斷,不用固定點數,避免因股價高低造成
門檻失真。趨勢相關型態(錘子 vs 吊人等)會參考前幾根 K 棒的走勢。

## 技術棧

| 層 | 技術 |
|----|------|
| 資料來源 | yfinance |
| 型態辨識 | 純 Python + pandas |
| 儲存 | SQLite (`sqlite3`) |
| 後端 API | Flask + flask-cors |
| 前端 | Next.js (App Router) + React |
| 圖表 | lightweight-charts |

## 已知限制

- yfinance 依賴 Yahoo Finance;某些受限網路環境會封鎖 Yahoo(回 403),此時
  請用 `seed_demo.py` 展示。
- 型態辨識為教學 / 參考用途,**不構成任何投資建議**。
