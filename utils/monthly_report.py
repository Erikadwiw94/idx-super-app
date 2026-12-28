"""Monthly PDF Report — generate laporan bulanan comprehensive.

Menggabungkan data dari:
  - Portfolio Tracker (holdings + P/L)
  - Alert System (triggered + active)
  - Watchlist Scoring (top 5)
  - Market Overview (IHSG + breadth)
  - RS vs IHSG

Output: PDF bytes siap untuk download button.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
from datetime import datetime
import io

from fpdf import FPDF
import pandas as pd
import streamlit as st


class ReportPDF(FPDF):
    """Custom PDF class dengan header/footer."""
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(30, 30, 30)
        self.cell(0, 8, "IDX Super App - Monthly Report", align="C")
        self.ln(10)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 5,
                  f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} · "
                  f"Page {self.page_no()} · "
                  f"Not investment advice",
                  align="C")

    def section_title(self, title):
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(20, 60, 120)
        self.cell(0, 8, title)
        self.ln(9)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(30, 30, 30)

    def metric_row(self, label, value, value_color=None):
        self.set_font("Helvetica", "", 10)
        self.cell(60, 6, label)
        if value_color:
            self.set_text_color(*value_color)
        self.set_font("Helvetica", "B", 10)
        self.cell(0, 6, value, ln=True)
        self.set_text_color(30, 30, 30)

    def table_from_df(self, df, col_widths=None, max_rows=None):
        """Render pandas DataFrame as simple table."""
        if df is None or df.empty:
            self.set_font("Helvetica", "I", 9)
            self.cell(0, 6, "(no data)", ln=True)
            return

        if max_rows:
            df = df.head(max_rows)

        # Header
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(220, 230, 240)
        cols = list(df.columns)
        if col_widths is None:
            col_widths = [180 / len(cols)] * len(cols)

        for col, w in zip(cols, col_widths):
            self.cell(w, 6, str(col)[:20], border=1, fill=True, align="C")
        self.ln()

        # Rows
        self.set_font("Helvetica", "", 8)
        for _, row in df.iterrows():
            for val, w in zip(row.values, col_widths):
                txt = str(val) if val is not None else "-"
                if len(txt) > 20:
                    txt = txt[:17] + "..."
                self.cell(w, 5, txt, border=1, align="C")
            self.ln()


@st.cache_data(ttl=600, show_spinner=False)
def generate_monthly_report():
    """Generate monthly PDF report. Return bytes."""
    # Import inside function to avoid circular
    from utils.portfolio_tracker import list_holdings
    from utils.portfolio_analytics import (
        compute_portfolio_analytics, compute_portfolio_vs_ihsg
    )
    from utils.alerts import list_alerts
    from utils.alert_evaluator import evaluate_alerts
    from utils.watchlist import get_tickers
    from utils.watchlist_scoring import compute_watchlist_scores

    # ---- Collect data ----
    holdings = list_holdings()
    alerts_all = list_alerts()
    alerts_active = [a for a in alerts_all if a["active"]]
    watchlist = get_tickers()

    # Portfolio analytics
    port_analytics = compute_portfolio_analytics(holdings) if holdings else None
    port_vs_ihsg = compute_portfolio_vs_ihsg(holdings) if holdings else None

    # Alerts eval
    alerts_eval = evaluate_alerts(alerts_active) if alerts_active else []
    triggered = [e for e in alerts_eval if e["triggered_now"]]

    # Watchlist scores (top 5)
    watchlist_scores = None
    if watchlist:
        try:
            watchlist_scores = compute_watchlist_scores(watchlist)
        except Exception:
            pass

    # Market overview (opsional)
    market = None
    try:
        from utils.analyzer.ext_fzn_idx import compute_fzn_market_overview
        market = compute_fzn_market_overview()
    except Exception:
        pass

    # ---- Generate PDF ----
    pdf = ReportPDF()
    pdf.add_page()

    # Cover / title
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(20, 60, 120)
    pdf.ln(5)
    pdf.cell(0, 12, "IDX Stock Analysis Report", ln=True, align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 6, datetime.now().strftime("%A, %d %B %Y"), ln=True, align="C")
    pdf.ln(5)

    # ---- Section 1: Portfolio Summary ----
    pdf.section_title("1. Portfolio Summary")

    if not holdings:
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 6, "No holdings in portfolio.", ln=True)
    else:
        s = port_analytics["_summary"]
        pnl_color = (0, 130, 0) if s["POS.Total_PnL"] >= 0 else (180, 0, 0)

        pdf.metric_row("Total Cost:", f"Rp {s['POS.Total_Cost']:,.0f}")
        pdf.metric_row("Total Value:", f"Rp {s['POS.Total_Value']:,.0f}")
        pdf.metric_row(
            "Total P/L:",
            f"Rp {s['POS.Total_PnL']:+,.0f} ({s['POS.Total_PnL_%']:+.2f}%)",
            value_color=pnl_color
        )
        pdf.metric_row("Holdings:", f"{s['POS.Holdings_Count']} "
                       f"({s['POS.Winners']} winners · {s['POS.Losers']} losers)")
        pdf.metric_row(f"Best:", f"{s['POS.Best_Ticker']} ({s['POS.Best_PnL_%']:+.2f}%)")
        pdf.metric_row(f"Worst:", f"{s['POS.Worst_Ticker']} ({s['POS.Worst_PnL_%']:+.2f}%)")

        if port_vs_ihsg and not port_vs_ihsg.get("_error"):
            pdf.ln(2)
            pdf.metric_row("Portfolio Return:", f"{port_vs_ihsg['POS.VS_IHSG.Portfolio_%']:+.2f}%")
            pdf.metric_row("IHSG Return:", f"{port_vs_ihsg['POS.VS_IHSG.IHSG_%']:+.2f}%")
            rs = port_vs_ihsg["POS.VS_IHSG.RS_%"]
            pdf.metric_row(
                "Relative Strength:",
                f"{rs:+.2f}% ({port_vs_ihsg['POS.VS_IHSG.Status']})",
                value_color=(0, 130, 0) if rs >= 0 else (180, 0, 0)
            )

        # Holdings table
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 7, "Holdings Detail", ln=True)
        pdf.table_from_df(
            pd.DataFrame(port_analytics["_rows"])[
                ["Ticker", "Qty", "Avg Price", "Current", "P/L", "P/L %"]
            ],
            col_widths=[25, 25, 30, 30, 35, 35],
            max_rows=20
        )

    # ---- Section 2: Alerts ----
    pdf.ln(4)
    pdf.section_title("2. Alerts")

    if not alerts_all:
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 6, "No alerts configured.", ln=True)
    else:
        pdf.metric_row("Total Alerts:", f"{len(alerts_all)} ({len(alerts_active)} active)")
        pdf.metric_row(
            "Triggered:",
            f"{len(triggered)} alerts",
            value_color=(200, 100, 0) if triggered else (0, 100, 0)
        )

        if triggered:
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 6, "Triggered Alerts:", ln=True)
            df_trig = pd.DataFrame([
                {
                    "Ticker": e["ticker"],
                    "Type": e["alert_label"][:30],
                    "Target": e["target_value"],
                    "Current": str(e["current_value"])[:15],
                }
                for e in triggered
            ])
            pdf.table_from_df(df_trig, col_widths=[25, 60, 30, 35], max_rows=15)

    # ---- Section 3: Watchlist Scores (top 5) ----
    pdf.ln(4)
    pdf.section_title("3. Watchlist Top 5")

    if not watchlist:
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 6, "Watchlist is empty.", ln=True)
    elif not watchlist_scores or watchlist_scores.get("_error"):
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 6, "Watchlist scoring unavailable (compute first in dashboard).", ln=True)
    else:
        valid = [r for r in watchlist_scores["_rows"] if r["score"] is not None]
        if valid:
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 7, f"Top 5 by Composite Score (from {len(valid)} tickers)", ln=True)
            df_wl = pd.DataFrame(valid[:5])[
                ["ticker", "score", "price", "bandar_signal", "rsi", "pe"]
            ]
            df_wl.columns = ["Ticker", "Score", "Price", "Bandar", "RSI", "PE"]
            pdf.table_from_df(df_wl, col_widths=[25, 20, 30, 35, 20, 25])

    # ---- Section 4: Market Context ----
    pdf.ln(4)
    pdf.section_title("4. Market Context")

    if market and not market.get("_error"):
        ihsg = market.get("MARKET.IHSG")
        ihsg_chg = market.get("MARKET.IHSG_Chg")
        adv = market.get("MARKET.Advancing")
        dec = market.get("MARKET.Declining")
        turnover = market.get("MARKET.Turnover")

        if ihsg:
            pdf.metric_row("IHSG:", f"{ihsg:,.2f} ({ihsg_chg:+.2f})")
        if adv and dec:
            pdf.metric_row("Breadth:", f"{adv} advancing / {dec} declining")
        if turnover:
            pdf.metric_row("Turnover:", f"Rp {turnover/1e12:.2f}T")
        if market.get("MARKET.top_gainers"):
            pdf.metric_row("Top Gainer:", str(market.get("MARKET.top_gainers")))
        if market.get("MARKET.top_losers"):
            pdf.metric_row("Top Loser:", str(market.get("MARKET.top_losers")))
    else:
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 6, "Market data unavailable (fzn0x/idx not running or session expired).", ln=True)

    # ---- Section 5: Disclaimer ----
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(120, 0, 0)
    pdf.cell(0, 7, "Disclaimer", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(0, 5,
                   "This report is generated automatically from IDX Super App. "
                   "All indicators, scores, and alerts are for informational purposes only "
                   "and do not constitute investment advice. Past performance is not "
                   "indicative of future results. Do your own research before making "
                   "investment decisions.")

    # Return bytes
    buf = io.BytesIO()
    pdf.output(buf)
    return buf.getvalue()
