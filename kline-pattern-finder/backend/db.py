"""SQLite 存取層。

兩張表:
    ohlc      —— 每檔股票每日的 K 線 (Open/High/Low/Close/Volume)
    patterns  —— 每個 (股票, 日期) 命中的型態,一個型態一列
"""

from __future__ import annotations

import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "kline.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS ohlc (
    symbol TEXT NOT NULL,
    date   TEXT NOT NULL,
    open   REAL,
    high   REAL,
    low    REAL,
    close  REAL,
    volume INTEGER,
    PRIMARY KEY (symbol, date)
);

CREATE TABLE IF NOT EXISTS patterns (
    symbol   TEXT NOT NULL,
    date     TEXT NOT NULL,
    pattern  TEXT NOT NULL,
    label    TEXT,
    direction TEXT,
    PRIMARY KEY (symbol, date, pattern)
);

CREATE INDEX IF NOT EXISTS idx_patterns_pattern ON patterns(pattern);
CREATE INDEX IF NOT EXISTS idx_patterns_symbol  ON patterns(symbol);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def save_ohlc(symbol, rows):
    """rows: list[dict] with date/open/high/low/close/volume。以 upsert 寫入。"""
    with get_conn() as conn:
        conn.executemany(
            """INSERT INTO ohlc(symbol,date,open,high,low,close,volume)
               VALUES(:symbol,:date,:open,:high,:low,:close,:volume)
               ON CONFLICT(symbol,date) DO UPDATE SET
                 open=excluded.open, high=excluded.high, low=excluded.low,
                 close=excluded.close, volume=excluded.volume""",
            [{"symbol": symbol, **r} for r in rows],
        )


def save_patterns(symbol, rows):
    """rows: list[dict] with date/pattern/label/direction。先清掉該股票舊資料再寫入。"""
    with get_conn() as conn:
        conn.execute("DELETE FROM patterns WHERE symbol=?", (symbol,))
        if rows:
            conn.executemany(
                """INSERT OR REPLACE INTO patterns(symbol,date,pattern,label,direction)
                   VALUES(:symbol,:date,:pattern,:label,:direction)""",
                [{"symbol": symbol, **r} for r in rows],
            )


def load_ohlc(symbol):
    with get_conn() as conn:
        cur = conn.execute(
            "SELECT date,open,high,low,close,volume FROM ohlc "
            "WHERE symbol=? ORDER BY date", (symbol,))
        return [dict(r) for r in cur.fetchall()]


def load_patterns(symbol=None, pattern=None):
    sql = "SELECT symbol,date,pattern,label,direction FROM patterns WHERE 1=1"
    args = []
    if symbol:
        sql += " AND symbol=?"
        args.append(symbol)
    if pattern:
        sql += " AND pattern=?"
        args.append(pattern)
    sql += " ORDER BY date DESC"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def list_symbols():
    with get_conn() as conn:
        cur = conn.execute("SELECT DISTINCT symbol FROM ohlc ORDER BY symbol")
        return [r["symbol"] for r in cur.fetchall()]
