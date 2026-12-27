"""Watchlist manager — simpan saham favorit di tabel SQLite."""
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = "/home/server/idx-super-app/stock_data.db"


def _get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


def _init_table():
    """Buat tabel watchlist kalau belum ada."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS watchlist (
                ticker TEXT PRIMARY KEY,
                name TEXT,
                added_at TEXT,
                note TEXT,
                target_price REAL,
                stop_loss REAL
            )
        """)


def add_ticker(ticker, name="", note="", target_price=None, stop_loss=None):
    """Tambah ticker ke watchlist. Return (ok, msg)."""
    _init_table()
    ticker = ticker.upper().strip()
    if not ticker:
        return False, "Ticker kosong"
    try:
        with _get_conn() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO watchlist 
                   (ticker, name, added_at, note, target_price, stop_loss)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (ticker, name, datetime.now().isoformat(), note, target_price, stop_loss)
            )
        return True, f"✅ {ticker} ditambahkan ke watchlist"
    except Exception as e:
        return False, f"Error: {e}"


def remove_ticker(ticker):
    """Hapus ticker dari watchlist."""
    _init_table()
    ticker = ticker.upper().strip()
    try:
        with _get_conn() as conn:
            conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        return True, f"✅ {ticker} dihapus"
    except Exception as e:
        return False, f"Error: {e}"


def list_watchlist():
    """Return list of dict: [{'ticker','name','note','target_price','stop_loss','added_at'}]."""
    _init_table()
    try:
        with _get_conn() as conn:
            cur = conn.execute(
                "SELECT ticker, name, note, target_price, stop_loss, added_at FROM watchlist ORDER BY added_at DESC"
            )
            rows = cur.fetchall()
        return [
            {"ticker": r[0], "name": r[1] or "", "note": r[2] or "",
             "target_price": r[3], "stop_loss": r[4], "added_at": r[5]}
            for r in rows
        ]
    except Exception:
        return []


def get_tickers():
    """Return list of ticker codes saja."""
    return [w["ticker"] for w in list_watchlist()]


def is_in_watchlist(ticker):
    return ticker.upper().strip() in get_tickers()
