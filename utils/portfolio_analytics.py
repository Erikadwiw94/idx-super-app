"""Portfolio analytics — P/L, allocation, benchmark vs IHSG.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=300, show_spinner=False)
def _current_price(ticker):
    """Ambil harga terkini via yfinance (fallback ke DB)."""
    try:
        tk_jk = ticker if ticker.endswith(".JK") else f"{ticker}.JK"
        df = yf.Ticker(tk_jk).history(period="5d", auto_adjust=False)
        if df is not None and not df.empty:
            return float(df["Close"].iloc[-1])
    except Exception:
        pass
    # Fallback: DB
    try:
        import sqlite3
        with sqlite3.connect("/home/server/idx-super-app/stock_data.db") as conn:
            row = conn.execute(
                "SELECT close FROM uploaded_prices WHERE ticker = ? ORDER BY date DESC LIMIT 1",
                (ticker.upper(),)
            ).fetchone()
            if row:
                return float(row[0])
    except Exception:
        pass
    return None


@st.cache_data(ttl=300, show_spinner=False)
def compute_portfolio_analytics(holdings):
    """Hitung P/L, allocation, metrics untuk daftar holdings.

    Args:
        holdings: list of dict (dari list_holdings())

    Returns:
        dict {_rows: [...], _summary: {...}, _allocation: [...], _count}
    """
    if not holdings:
        return {"_error": "Portfolio kosong", "_count": 0}

    rows = []
    total_cost = 0.0
    total_value = 0.0

    for h in holdings:
        price = _current_price(h["ticker"])
        qty = h["qty"]
        avg = h["avg_price"]
        cost = qty * avg

        if price is not None:
            value = qty * price
            pnl = value - cost
            pnl_pct = (pnl / cost * 100) if cost > 0 else 0
        else:
            value = cost
            pnl = 0
            pnl_pct = 0

        rows.append({
            "ID": h["id"],
            "Ticker": h["ticker"],
            "Qty": qty,
            "Avg Price": round(avg, 2),
            "Current": round(price, 2) if price else None,
            "Cost": round(cost, 2),
            "Value": round(value, 2),
            "P/L": round(pnl, 2),
            "P/L %": round(pnl_pct, 2),
            "Purchase Date": h.get("purchase_date", ""),
            "Notes": h.get("notes", ""),
        })
        total_cost += cost
        total_value += value

    # Sort by P/L% descending
    rows.sort(key=lambda r: r["P/L %"], reverse=True)

    # Total
    total_pnl = total_value - total_cost
    total_pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0

    # Winners/losers
    winners = [r for r in rows if r["P/L"] > 0]
    losers = [r for r in rows if r["P/L"] < 0]

    # Allocation (by ticker)
    allocation = [
        {"ticker": r["Ticker"], "value": r["Value"],
         "pct": round(r["Value"] / total_value * 100, 2) if total_value > 0 else 0}
        for r in rows
    ]
    allocation.sort(key=lambda x: x["value"], reverse=True)

    # Summary
    summary = {
        "POS.Total_Cost": round(total_cost, 2),
        "POS.Total_Value": round(total_value, 2),
        "POS.Total_PnL": round(total_pnl, 2),
        "POS.Total_PnL_%": round(total_pnl_pct, 2),
        "POS.Holdings_Count": len(rows),
        "POS.Winners": len(winners),
        "POS.Losers": len(losers),
        "POS.Best_Ticker": rows[0]["Ticker"] if rows else None,
        "POS.Best_PnL_%": rows[0]["P/L %"] if rows else 0,
        "POS.Worst_Ticker": rows[-1]["Ticker"] if rows else None,
        "POS.Worst_PnL_%": rows[-1]["P/L %"] if rows else 0,
    }

    return {
        "_rows": rows,
        "_summary": summary,
        "_allocation": allocation,
        "_count": len(rows),
    }


@st.cache_data(ttl=300, show_spinner=False)
def compute_portfolio_vs_ihsg(holdings):
    """Bandingkan performa portfolio vs IHSG (weighted return)."""
    if not holdings:
        return {"_error": "Portfolio kosong"}

    try:
        ihsg = yf.Ticker("^JKSE").history(period="1y", auto_adjust=False)
        if ihsg is None or ihsg.empty:
            return {"_error": "IHSG tidak bisa diambil"}
        ihsg_ret = float((ihsg["Close"].iloc[-1] / ihsg["Close"].iloc[0] - 1) * 100)
    except Exception as e:
        return {"_error": f"IHSG: {str(e)[:80]}"}

    # Portfolio weighted return
    total_cost = 0.0
    total_value = 0.0
    for h in holdings:
        price = _current_price(h["ticker"])
        total_cost += h["qty"] * h["avg_price"]
        total_value += h["qty"] * (price or h["avg_price"])

    port_ret = ((total_value - total_cost) / total_cost * 100) if total_cost > 0 else 0
    rs = port_ret - ihsg_ret

    return {
        "POS.VS_IHSG.Portfolio_%": round(port_ret, 2),
        "POS.VS_IHSG.IHSG_%": round(ihsg_ret, 2),
        "POS.VS_IHSG.RS_%": round(rs, 2),
        "POS.VS_IHSG.Status": "OUTPERFORM" if rs > 0 else "UNDERPERFORM",
        "_count": 4,
    }
