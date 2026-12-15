import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "stock_data.db"

def _conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_table():
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS uploaded_prices (
                date TEXT NOT NULL, ticker TEXT NOT NULL,
                company_name TEXT, remarks TEXT, prev_close REAL,
                open REAL, first_trade REAL, high REAL, low REAL, close REAL, change REAL,
                volume REAL, value REAL, frequency REAL,
                index_individual REAL, offer REAL, offer_volume REAL,
                bid REAL, bid_volume REAL, listed_shares REAL,
                tradable_shares REAL, weight_for_index REAL,
                foreign_sell REAL, foreign_buy REAL,
                non_regular_volume REAL, non_regular_value REAL, non_regular_frequency REAL,
                source_file TEXT,
                PRIMARY KEY (date, ticker)
            )
        """)

def save(df: pd.DataFrame):
    init_table()
    df = df.copy()

    with _conn() as c:
        cursor = c.execute("PRAGMA table_info(uploaded_prices)")
        db_cols = [row[1] for row in cursor.fetchall()]

    cols_to_keep = [col for col in df.columns if col in db_cols]
    df = df[cols_to_keep]

    # Robust: handle both datetime & string
    if "date" in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df["date"]):
            df["date"] = df["date"].dt.strftime("%Y-%m-%d")
        else:
            df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
            df = df.dropna(subset=["date"])

    with _conn() as c:
        df.to_sql("_tmp_upload", c, if_exists="replace", index=False)
        col_str = ", ".join(df.columns)
        c.execute(f"INSERT OR REPLACE INTO uploaded_prices ({col_str}) SELECT {col_str} FROM _tmp_upload")
        c.execute("DROP TABLE _tmp_upload")

def load(ticker: str | None = None) -> pd.DataFrame:
    init_table()
    q = "SELECT * FROM uploaded_prices"
    params = ()
    if ticker:
        q += " WHERE ticker = ?"
        params = (ticker.upper(),)
    q += " ORDER BY date"
    with _conn() as c:
        return pd.read_sql(q, c, params=params, parse_dates=["date"])

def get_summary() -> pd.DataFrame:
    init_table()
    with _conn() as c:
        q = """
            SELECT date as "Tanggal", COUNT(DISTINCT ticker) as "Jumlah Saham", 
                   SUM(volume) as "Total Volume", source_file as "File Sumber"
            FROM uploaded_prices 
            GROUP BY date, source_file 
            ORDER BY date DESC
        """
        return pd.read_sql(q, c)

def get_dates() -> list:
    init_table()
    with _conn() as c:
        df = pd.read_sql("SELECT DISTINCT date FROM uploaded_prices ORDER BY date DESC", c)
    return df['date'].tolist() if not df.empty else []

def get_tickers(date: str) -> list:
    init_table()
    with _conn() as c:
        df = pd.read_sql("SELECT DISTINCT ticker FROM uploaded_prices WHERE date = ? ORDER BY ticker", c, params=(date,))
    return df['ticker'].tolist() if not df.empty else []
