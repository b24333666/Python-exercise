# K線型態查詢系統

輸入股票代號 → 用 **yfinance** 抓取日 K 線 → 自動辨識 **蠟燭圖型態**、並從候選股池
找出 **量/MA/EMA/K線綜合最相似** 的股票 → 存入 **SQLite** → 由 **Flask** 提供 REST API
→ **Next.js** 前端以互動式 K 線圖呈現、標記型態,並用 4 張可切換時間單位的線圖比較相似股。

```
kline-pattern-finder/
├── backend/            Flask API + yfinance + SQLite + 型態辨識 / 相似度引擎
│   ├── app.py          Flask 進入點與 REST 端點
│   ├── patterns.py     蠟燭圖型態辨識(29 種型態)
│   ├── indicators.py   MA / EMA 計算與日→週→月重取樣
│   ├── similarity.py   四維度(收盤/量/MA/EMA)相似度排序
│   ├── universe.py     候選股池(Yahoo screener + 靜態後備清單)
│   ├── data.py         yfinance 下載 → 偵測 → 寫入 SQLite,及相似度彙整
│   ├── db.py           SQLite schema 與存取
│   ├── seed_demo.py    離線示範資料(可種入整個合成股池)
│   ├── requirements.txt
│   └── kline.db        (執行後自動產生)
└── frontend/           Next.js (App Router) 前端
    ├── app/            page.js / layout.js / globals.css
    ├── components/     CandleChart.js / LineChart.js / CompareGrid.js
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
python seed_demo.py DEMO         # 僅產生代號 DEMO 的合成 K 線與型態
python seed_demo.py --universe   # 產生 DEMO + 一組合成候選股(可離線試相似度/四圖)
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
| POST | `/api/similar` | body `{symbol, period, top, download_universe}` → 回傳最相似的前 N 檔 |
| GET  | `/api/series?symbol=&unit=1d\|1wk\|1mo&ma=&ema=` | 線圖序列(close/MA/EMA/volume),可選時間單位 |

`period` 可用 `1mo/3mo/6mo/1y/2y…`,`interval` 預設 `1d`(yfinance 格式)。

## 相似股票比較

按「找相似股」會把目標股票與候選股池的每一檔,在 **收盤價、交易量、MA、EMA**
四個維度上各自算 Pearson 相關係數(相關係數對縮放/位移不敏感,等同先正規化再比對,
故不同價位的股票也能公平比較),再加權平均(預設 價 0.4、量/MA/EMA 各 0.2)成總分排序。

結果呈現為排名清單 + **4 張線圖**:目標股 + 前 3 名相似股,每張圖可**各自切換
日 / 週 / 月**時間單位(以重取樣日資料達成,切換不需重新下載)。

候選股池由 `universe.py` 提供:優先打 Yahoo predefined screener(most_actives…)取得
清單,失敗時退回內建靜態清單;可用環境變數 `KLINE_UNIVERSE`(逗號分隔代號)覆蓋。
> Yahoo 並沒有「一次列出全部股票」的公開端點,故以 screener 熱門股清單近似「全市場」。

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
