"""Portfolio Tracker — simpan holdings + P/L calculation.

Tabel `portfolio` di stock_data.db:
  id, ticker, qty, avg_price, purchase_date, notes, added_at

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import sqlite3
from datetime import datetime


DB_PATH = "/home/server/idx-super-app/stock_data.db"


def _get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


def _init_table():
    """Buat tabel portfolio kalau belum ada."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS portfolio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                qty REAL NOT NULL,
                avg_price REAL NOT NULL,
                purchase_date TEXT,
                notes TEXT,
                added_at TEXT
            )
        """)


def add_holding(ticker, qty, avg_price, purchase_date=None, notes=""):
    """Tambah holding ke portfolio."""
    _init_table()
    tk = ticker.upper().strip().replace(".JK", "")
    if not tk or qty <= 0 or avg_price <= 0:
        return False, "Ticker/qty/price tidak valid"

    try:
        with _get_conn() as conn:
            conn.execute(
                """INSERT INTO portfolio (ticker, qty, avg_price, purchase_date, notes, added_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (tk, float(qty), float(avg_price), purchase_date or "", notes,
                 datetime.now().isoformat())
            )
        return True, f"✅ {tk} × {qty:,.0f} @ {avg_price:,.0f} ditambahkan"
    except Exception as e:
        return False, f"Error: {e}"


def update_holding(holding_id, qty=None, avg_price=None, notes=None):
    """Update holding. Passing None untuk field yang tidak diubah."""
    _init_table()
    try:
        with _get_conn() as conn:
            updates = []
            params = []
            if qty is not None:
                updates.append("qty = ?")
                params.append(float(qty))
            if avg_price is not None:
                updates.append("avg_price = ?")
                params.append(float(avg_price))
            if notes is not None:
                updates.append("notes = ?")
                params.append(notes)
            if not updates:
                return False, "Tidak ada field yang di-update"
            params.append(holding_id)
            conn.execute(f"UPDATE portfolio SET {', '.join(updates)} WHERE id = ?", params)
        return True, "✅ Holding diperbarui"
    except Exception as e:
        return False, f"Error: {e}"


def remove_holding(holding_id):
    """Hapus holding."""
    _init_table()
    try:
        with _get_conn() as conn:
            conn.execute("DELETE FROM portfolio WHERE id = ?", (holding_id,))
        return True, "✅ Holding dihapus"
    except Exception as e:
        return False, f"Error: {e}"


def list_holdings():
    """Return list of dict."""
    _init_table()
    try:
        with _get_conn() as conn:
            cur = conn.execute(
                "SELECT id, ticker, qty, avg_price, purchase_date, notes, added_at "
                "FROM portfolio ORDER BY added_at DESC"
            )
            rows = cur.fetchall()
        return [
            {
                "id": r[0], "ticker": r[1], "qty": r[2], "avg_price": r[3],
                "purchase_date": r[4] or "", "notes": r[5] or "", "added_at": r[6]
            }
            for r in rows
        ]
    except Exception:
        return []


def clear_all():
    """Hapus semua holdings. Hati-hati."""
    _init_table()
    with _get_conn() as conn:
        conn.execute("DELETE FROM portfolio")
    return True, "Semua holding dihapus"
