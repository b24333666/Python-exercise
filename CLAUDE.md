# CLAUDE.md

Guidance for AI assistants (and humans) working in this repository.

## What this repository is

`Python-exercise` is a **personal learning / practice repository**, not a
deployable application. It collects small standalone scripts written while
learning Python, web scraping, SQL, and front-end JavaScript. Most files are
self-contained exercises — there is **no package, no build system, no test
suite, and no shared entry point**. Many comments and `print` output are in
Traditional Chinese (zh-TW).

> **Exception — `kline-pattern-finder/`** is the one real, full-stack project in
> the repo (「K線型態查詢系統」, a candlestick-pattern query system). Unlike the
> loose exercises, it *does* have its own structure, dependency files, and a
> README, and normal software-engineering practices apply to it. See
> [The `kline-pattern-finder` project](#the-kline-pattern-finder-project) below.

Because these are learning artifacts, expect:

- Duplicated files across folders (e.g. the `homework*.py` sets exist in both
  `ex/` and `homework 4號/`).
- Experimental, commented-out, and intentionally broken code — several scripts
  contain typos or non-working lines that were part of the learning process.
- No dependency manifest (`requirements.txt` / `pyproject.toml` do not exist).

**Do not "fix", refactor, deduplicate, or reformat existing exercises unless
explicitly asked.** Preserving the original (sometimes buggy) state is often the
point. When adding something new, prefer creating a new file/folder over editing
old ones.

## Repository layout

| Path | Contents |
|------|----------|
| `ex/` | Beginner Python exercises — `homework1..10`, plus small demos (`bmi.py`, `CtoF.py`, `99.py` multiplication table, `re1.py` regex, `global.py`, email/smtp tests). |
| `homework 4號/` | A near-duplicate homework set (`homework1..12`). Folder name contains a space and Chinese characters — quote it in shell commands. |
| `bank/` | Web-scraping + SQLite experiments: PTT scrapers (`ptt-1.py`, `NEWptt-*.py`, `pttfc.py`), exchange-rate scraper into SQLite (`bankgwt_1.py`), `SQLitebank1.py`. Contains `test.db` and a `.vscode/` folder. |
| `PM2.5/` | Air-quality (PM2.5) open-data pipeline experiments. `auto_1.py` downloads a CSV and does MD5 change-detection; `beauti.py`/`serach.py`/`PM25-*.py` are scraping/urlparse demos. |
| `PM2.5/SQLite ver/` | `CSVtoSQL_PM25.py` and `CSVtoSQLplus2..4.py` — fetch EPA open data and load it into SQLite. |
| `PM2.5/MySQL ver/` | Same pipeline retargeted to MySQL via `MySQLdb`; JSON variants (`Jsonsql.py`, `jsonsql2.py`, `jsonsql3.py`) and a Django-style `sqlmanage.py`. |
| `HTML/` | Static HTML pages (`home.html`, `test.html`, `123.html`) plus image assets. |
| `kline-pattern-finder/` | **Real full-stack project — 「K線型態查詢系統」.** Flask + yfinance + SQLite backend and a Next.js frontend. See its own `README.md` and the section below. |
| `JSShared/` | Large third-party JavaScript course lab bundle (`AIENLabSrc(20171126)/Lab01..Lab13` + appendices). Reference material — HTML/JS canvas, DOM, storage, drag-drop demos. Treat as read-only vendor content. |
| Root scripts | `coin.py`, `six.py`/`external.py` (O'Reilly link-crawler from *Web Scraping with Python*), `sp1.py` (lottery-ball probability class), `sqlmanage.py` (Django views snippet), `coin.py`, `test.py`. |
| Data files | `YouBike.csv`, `YouBike.json`, `county.xml`, `*.db` SQLite files, `old_md5.txt` (MD5 cache for change-detection scripts). |

## Running the code

There is no runner or virtualenv checked in. Each script is executed directly:

```bash
python3 ex/bmi.py
python3 "homework 4號/homework12.py"      # note the quoted path
python3 "PM2.5/SQLite ver/CSVtoSQL_PM25.py"
```

Scripts that scrape the web or hit open-data APIs require network access; some
target endpoints (EPA open data, PTT, coinmarketcap, taqm.epa.gov.tw) may have
changed or gone offline since the exercises were written, so failures are
expected and are **not** bugs to fix unprompted.

### Dependencies (install ad hoc)

No manifest exists. Scripts import, as needed:

- `requests` — HTTP
- `beautifulsoup4` (imported as `bs4`) — HTML parsing
- `pandas` — occasional data handling
- `mysqlclient` (imported as `MySQLdb`) — the `PM2.5/MySQL ver/` scripts;
  requires a local MySQL server (`localhost`, user/pass `root`, db `PM25`)
- `sqlite3`, `urllib`, `re`, `hashlib`, `csv`, `json` — standard library

Install only what a specific script needs, e.g. `pip install requests beautifulsoup4`.

## The `kline-pattern-finder` project

「K線型態查詢系統」 (candlestick-pattern query system) is a self-contained
full-stack app living under `kline-pattern-finder/`. It is **not** an exercise —
treat it as a normal project: keep it working, add tests if you touch logic, and
follow its `README.md`.

- **Backend** (`backend/`): Flask REST API. `patterns.py` is a dependency-free
  candlestick-pattern engine (29 patterns, single/two/three-candle) operating on
  a pandas OHLC DataFrame; `indicators.py` computes MA/EMA and resamples daily
  bars to weekly/monthly; `similarity.py` ranks a candidate universe against a
  target by Pearson correlation across close/volume/MA/EMA; `universe.py` builds
  the candidate list (Yahoo screener + static fallback); `data.py` pulls quotes
  via **yfinance** and orchestrates analyze/find-similar; `db.py` persists OHLC +
  detected patterns to **SQLite** (`kline.db`); `app.py` exposes the endpoints
  (`/api/analyze`, `/api/ohlc`, `/api/hits`, `/api/patterns`, `/api/symbols`,
  `/api/similar`, `/api/series`). `seed_demo.py` generates deterministic
  synthetic data (`--universe` seeds a whole offline comparison pool).
- **Frontend** (`frontend/`): **Next.js** (App Router, JavaScript) using
  `lightweight-charts`. `CandleChart.js` renders candlesticks with pattern
  markers; `LineChart.js` renders a close/MA/EMA line with its own day/week/month
  toggle; `CompareGrid.js` lays out 4 charts (target + top-3 similar).

### Running / building it

```bash
# backend — run FROM backend/ (see path-shadowing note below)
cd kline-pattern-finder/backend && pip install -r requirements.txt && python app.py
# offline demo data when Yahoo is unreachable (--universe for similarity/compare):
cd kline-pattern-finder/backend && python seed_demo.py --universe
# frontend
cd kline-pattern-finder/frontend && npm install && npm run dev
```

### Gotchas specific to this project

- **`six.py` shadowing:** the repo root contains `six.py`, which shadows the
  real `six` package that `python-dateutil` (a pandas/yfinance dependency)
  imports. **Always run backend commands from inside `backend/`**, never from
  the repo root, or imports will crash with a `random.seed` TypeError.
- **Network policy:** yfinance hits Yahoo Finance; some sandboxes/egress
  policies block it (HTTP 403). That is an environment limit, not a bug — use
  `seed_demo.py` to demo offline. Do not try to route around a policy denial.
- **Next.js version:** pinned to a patched `15.x` (the `14.x` line carries a
  security advisory). Keep it on a patched release when upgrading.
- **Chart locale:** both chart components pass `localization: { locale: "en-US" }`
  to `createChart`. Some containers report an invalid locale tag (e.g.
  `en-US@posix`) that makes lightweight-charts throw while formatting axes and
  render blank charts — keep the explicit locale.
- The pattern engine uses **relative** geometry (body/shadow vs. range ratios),
  not fixed point thresholds — preserve that approach when adding patterns, and
  register new patterns in both `DETECTORS` and `PATTERN_META`. The similarity
  engine scores on **correlation** (scale-invariant) across close/volume/MA/EMA.

## Conventions observed in the codebase

- **Language:** identifiers and function names are English (often lowercase, no
  underscores — e.g. `getinternallinks`, `followexternalomly`); user-facing
  strings and comments are frequently zh-TW. Match the style of the file you are
  editing.
- **Encoding:** scraping scripts set `html.encoding = "UTF-8"` or encode with
  `UTF-8-sig`. Keep source files UTF-8.
- **Change detection pattern:** `auto_1.py` and `bankgwt_1.py` hash fetched
  content with `hashlib.md5` and compare against `old_md5.txt` before
  re-processing. Reuse this pattern rather than inventing a new one when a
  script needs "only act if the source changed".
- **SQL:** exercises build SQL with f-strings / string concatenation (not
  parameterized) — this is fine for these throwaway learning scripts, but do
  **not** copy that style into any new code intended to be real.
- **Databases:** SQLite `.db` files are committed alongside the scripts that
  create them. MySQL scripts assume a locally running server.

## Git workflow

- Default branch: `master`.
- Commit messages in history are short and often just a date (e.g. `1/18`,
  `01/03`, `1/21晚上`). New commits should still be clear and descriptive in
  English or Chinese.
- Work on a feature branch and open a PR rather than committing directly to
  `master`. Do not create a PR unless explicitly asked.

## Guidance for AI assistants

1. **Scope changes narrowly.** This repo is an archive of exercises; broad
   sweeps (mass renames, formatting, "cleanup") destroy the learning record.
   Touch only what the task names.
2. **New work → new file/folder.** Prefer additive changes.
3. **Leave intentional bugs alone** unless the task is explicitly to fix them.
4. **Don't add tooling** (linters, formatters, CI, requirements files) unless
   asked — their absence is deliberate.
5. **Watch the paths with spaces / Chinese characters** (`homework 4號`,
   `PM2.5/SQLite ver`, `PM2.5/MySQL ver`) — always quote them.
6. **Treat `JSShared/` as vendor/reference material** — do not modify it.
