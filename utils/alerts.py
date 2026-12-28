"""Alert System — simpan alert conditions, evaluate otomatis.

Alert types:
  price_below      → saat harga < value
  price_above      → saat harga > value
  rsi_above        → saat RSI > value (overbought)
  rsi_below        → saat RSI < value (oversold)
  pe_below         → saat PE < value (undervalued)
  change_pct_above → saat daily change > value
  volume_ratio_above → saat volume/avg20 > value (spike)
  bandar_accumulation → saat fzn bandar detect = accumulation
  seasonality_good → saat bulan ini termasuk best 3 month

Tabel `alerts` di stock_data.db:
  id, ticker, alert_type, value, notes, active, triggered_at, triggered_value, created_at

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import sqlite3
from datetime import datetime


DB_PATH = "/home/server/idx-super-app/stock_data.db"

ALERT_TYPES = {
    "price_below":      "Harga turun di bawah",
    "price_above":      "Harga naik di atas",
    "rsi_above":        "RSI di atas (overbought)",
    "rsi_below":        "RSI di bawah (oversold)",
    "pe_below":         "PE di bawah (undervalued)",
    "change_pct_above": "Daily change % > (momentum)",
    "volume_ratio_above": "Volume / avg20 > (spike)",
    "bandar_accumulation": "Bandar signal = accumulation",
    "seasonality_good": "Seasonality bulan ini bagus (top 3)",
}


def _get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


def _init_table():
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                value REAL,
                notes TEXT,
                active INTEGER DEFAULT 1,
                triggered_at TEXT,
                triggered_value REAL,
                created_at TEXT
            )
        """)


def add_alert(ticker, alert_type, value=None, notes=""):
    """Tambah alert baru."""
    _init_table()
    tk = ticker.upper().strip().replace(".JK", "")
    if alert_type not in ALERT_TYPES:
        return False, f"Alert type tidak valid: {alert_type}"
    if alert_type not in ("bandar_accumulation", "seasonality_good"):
        if value is None or value <= 0:
            return False, f"Value wajib untuk tipe {alert_type}"

    try:
        with _get_conn() as conn:
            conn.execute(
                """INSERT INTO alerts (ticker, alert_type, value, notes, active, created_at)
                   VALUES (?, ?, ?, ?, 1, ?)""",
                (tk, alert_type, value, notes, datetime.now().isoformat())
            )
        return True, f"✅ Alert {tk} · {ALERT_TYPES[alert_type]}"
    except Exception as e:
        return False, f"Error: {e}"


def remove_alert(alert_id):
    _init_table()
    try:
        with _get_conn() as conn:
            conn.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
        return True, "✅ Alert dihapus"
    except Exception as e:
        return False, f"Error: {e}"


def toggle_alert(alert_id):
    """Aktif/nonaktifkan alert."""
    _init_table()
    try:
        with _get_conn() as conn:
            cur = conn.execute("SELECT active FROM alerts WHERE id = ?", (alert_id,))
            row = cur.fetchone()
            if not row:
                return False, "Alert tidak ditemukan"
            new_state = 0 if row[0] == 1 else 1
            conn.execute("UPDATE alerts SET active = ? WHERE id = ?", (new_state, alert_id))
        return True, f"✅ Alert {'diaktifkan' if new_state else 'dinonaktifkan'}"
    except Exception as e:
        return False, f"Error: {e}"


def reset_trigger(alert_id):
    """Reset trigger (hapus triggered_at)."""
    _init_table()
    try:
        with _get_conn() as conn:
            conn.execute(
                "UPDATE alerts SET triggered_at = NULL, triggered_value = NULL WHERE id = ?",
                (alert_id,)
            )
        return True, "✅ Trigger di-reset"
    except Exception as e:
        return False, f"Error: {e}"


def list_alerts(active_only=False):
    """Return list of dict."""
    _init_table()
    try:
        with _get_conn() as conn:
            q = "SELECT id, ticker, alert_type, value, notes, active, triggered_at, triggered_value, created_at FROM alerts"
            if active_only:
                q += " WHERE active = 1"
            q += " ORDER BY created_at DESC"
            cur = conn.execute(q)
            rows = cur.fetchall()
        return [
            {
                "id": r[0], "ticker": r[1], "alert_type": r[2],
                "value": r[3], "notes": r[4] or "",
                "active": bool(r[5]),
                "triggered_at": r[6], "triggered_value": r[7],
                "created_at": r[8],
                "alert_label": ALERT_TYPES.get(r[2], r[2]),
            }
            for r in rows
        ]
    except Exception:
        return []


def mark_triggered(alert_id, triggered_value):
    """Update triggered state."""
    _init_table()
    try:
        with _get_conn() as conn:
            conn.execute(
                "UPDATE alerts SET triggered_at = ?, triggered_value = ? WHERE id = ?",
                (datetime.now().isoformat(), triggered_value, alert_id)
            )
        return True
    except Exception:
        return False
