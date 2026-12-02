import io
import re
import pandas as pd
import pdfplumber

# Kolom wajib untuk mesin analisa
REQUIRED_COLS = ["date", "ticker", "open", "high", "low", "close", "volume"]

# Pemetaan persis sesuai nama kolom di Excel Anda
COLUMN_MAP = {
    "kode saham": "ticker",
    "nama perusahaan": "company_name",
    "remarks": "remarks",
    "sebelumnya": "prev_close",
    "open price": "open",
    "tanggal perdagangan terakhir": "date_raw",
    "first trade": "first_trade",
    "tertinggi": "high",
    "terendah": "low",
    "penutupan": "close",
    "selisih": "change",
    "volume": "volume",
    "nilai": "value",
    "frekuensi": "frequency",
    "index individual": "index_individual",
    "offer": "offer",
    "offer volume": "offer_volume",
    "bid": "bid",
    "bid volume": "bid_volume",
    "listed shares": "listed_shares",
    "tradeble shares": "tradable_shares",
    "weight for index": "weight_for_index",
    "foreign sell": "foreign_sell",
    "foreign buy": "foreign_buy",
    "non regular volume": "non_regular_volume",
    "non regular value": "non_regular_value",
    "non regular frequency": "non_regular_frequency",
    
    # Fallback untuk file Margin (jika ada)
    "terakhir (m)": "close",
    "tertinggi (m)": "high",
    "terendah (m)": "low"
}

def parse_excel(file) -> pd.DataFrame:
    xls = pd.ExcelFile(file)
    df = pd.read_excel(xls, sheet_name=0)
    return df

def parse_pdf(file) -> pd.DataFrame:
    rows = []
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            for tbl in page.extract_tables():
                if tbl and len(tbl) > 1:
                    header = [str(c).strip() if c else f"col_{i}" for i, c in enumerate(tbl[0])]
                    rows.append(pd.DataFrame(tbl[1:], columns=header))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()

def normalize(df: pd.DataFrame, default_ticker: str = "") -> pd.DataFrame:
    if df.empty:
        raise ValueError("File kosong.")
        
    df = df.copy()
    # Bersihkan nama kolom: lowercase, hapus spasi berlebih
    df.columns = [str(c).strip().lower() for c in df.columns]
    df.columns = [re.sub(r'\s+', ' ', c) for c in df.columns]
    
    # Rename berdasarkan mapping persis
    df = df.rename(columns=COLUMN_MAP)
    
    # --- LOGIKA ANTI-ERROR (FALLBACK) ---
    if "ticker" not in df.columns: df["ticker"] = default_ticker
    if "close" not in df.columns: df["close"] = 0
    if "open" not in df.columns: df["open"] = df["close"]
    if "high" not in df.columns: df["high"] = df["close"]
    if "low" not in df.columns: df["low"] = df["close"]
    if "volume" not in df.columns: df["volume"] = 0

    # Parsing Tanggal Indonesia
    def parse_indo_date(val):
        if pd.isna(val): return pd.NaT
        val = str(val).strip()
        month_map = {"jan": "01", "feb": "02", "mar": "03", "apr": "04", "mei": "05", "jun": "06", "jul": "07", "agu": "08", "sep": "09", "okt": "10", "nov": "11", "des": "12"}
        match = re.search(r"(\d+)\s+([a-zA-Z]+)\s+(\d+)", val)
        if match:
            day, month_str, year = match.groups()
            month = month_map.get(month_str.lower()[:3], "01")
            return pd.to_datetime(f"{year}-{month}-{day}")
        return pd.to_datetime(val, errors="coerce")

    if "date_raw" in df.columns:
        df["date"] = df["date_raw"].apply(parse_indo_date)
    elif "date" not in df.columns:
        df["date"] = pd.Timestamp.now().normalize()

    # Konversi tipe data numerik
    num_cols = [
        "open", "high", "low", "close", "volume", "value", "frequency",
        "prev_close", "first_trade", "change", "index_individual",
        "offer", "offer_volume", "bid", "bid_volume", "listed_shares",
        "tradable_shares", "weight_for_index", "foreign_sell", "foreign_buy",
        "non_regular_volume", "non_regular_value", "non_regular_frequency"
    ]
    for c in num_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Bersihkan data yang tidak valid
    df = df.dropna(subset=["date", "close"])
    df["ticker"] = df["ticker"].astype(str).str.upper().str.strip()
    
    return df.sort_values(["ticker", "date"]).reset_index(drop=True)
