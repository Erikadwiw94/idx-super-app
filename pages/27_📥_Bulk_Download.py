import streamlit as st
import httpx
import json
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="Bulk Download Broker", page_icon="📥", layout="wide")
st.title("📥 Bulk Download - Broker Summary")
st.write("Unduh data broker summary untuk beberapa saham sekaligus dari server MCP.")

MCP_SERVER_URL = "http://localhost:8000/mcp"

tickers_input = st.text_area(
    "Daftar Saham (pisahkan dengan koma atau baris baru):",
    value="BBCA, BBRI, BMRI, TLKM, ASII",
    height=100
)

col1, col2 = st.columns(2)
with col1:
    period = st.selectbox("Periode:", ["1 Hari", "1 Minggu", "1 Bulan", "1 Tahun"])
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    process = st.button("🚀 Download Semua", type="primary", width="stretch")

end_date = datetime.now()
if period == "1 Hari":
    start_date = end_date - timedelta(days=1)
elif period == "1 Minggu":
    start_date = end_date - timedelta(weeks=1)
elif period == "1 Bulan":
    start_date = end_date - timedelta(days=30)
else:
    start_date = end_date - timedelta(days=365)

def parse_mcp_response(response):
    text = response.text
    if "data:" in text:
        for line in reversed(text.split("\n")):
            if line.startswith("data:"):
                data_str = line[5:].strip()
                if data_str:
                    try:
                        return json.loads(data_str)
                    except Exception:
                        pass
    try:
        return response.json()
    except Exception:
        return {}

def get_session():
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    with httpx.Client(timeout=30.0) as client:
        init_payload = {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "streamlit", "version": "1.0"}}
        }
        init_resp = client.post(MCP_SERVER_URL, json=init_payload, headers=headers)
        session_id = init_resp.headers.get("mcp-session-id")
        if not session_id:
            return None, headers
        headers["Mcp-Session-Id"] = session_id
        client.post(
            MCP_SERVER_URL,
            json={"jsonrpc": "2.0", "method": "notifications/initialized"},
            headers=headers
        )
        return session_id, headers

if process:
    tickers = [t.strip().upper() for t in tickers_input.replace("\n", ",").split(",") if t.strip()]
    if not tickers:
        st.error("Masukkan minimal satu saham.")
        st.stop()

    st.info(f"Memproses {len(tickers)} saham untuk periode {period}...")
    results = {}
    progress = st.progress(0)

    for i, tkr in enumerate(tickers):
        try:
            session_id, headers = get_session()
            if not session_id:
                results[tkr] = {"error": "Gagal membuat sesi MCP"}
                progress.progress((i + 1) / len(tickers))
                continue

            tool_payload = {
                "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {
                    "name": "get_broker_summary",
                    "arguments": {
                        "code": tkr,
                        "start": start_date.strftime("%Y-%m-%d"),
                        "end": end_date.strftime("%Y-%m-%d")
                    }
                }
            }
            with httpx.Client(timeout=120.0) as client:
                resp = client.post(MCP_SERVER_URL, json=tool_payload, headers=headers)
                parsed = parse_mcp_response(resp)

            if "result" in parsed and "content" in parsed["result"]:
                raw_text = parsed["result"]["content"][0]["text"]
                results[tkr] = json.loads(raw_text)
            else:
                results[tkr] = {"error": "Format respons tidak dikenali"}
        except Exception as e:
            results[tkr] = {"error": str(e)}
        progress.progress((i + 1) / len(tickers))

    st.success(f"✅ Selesai memproses {len(results)} saham!")

    # Ringkasan
    summary_rows = []
    for tkr, data in results.items():
        if "error" in data:
            summary_rows.append({"Saham": tkr, "Status": "❌ Error", "Total Nilai": "-", "Total Lot": "-"})
        else:
            summary = data.get("summary", {})
            summary_rows.append({
                "Saham": tkr,
                "Status": "✅ OK",
                "Total Nilai": summary.get("total_value_raw", "-"),
                "Total Lot": summary.get("total_lot", "-")
            })

    st.dataframe(pd.DataFrame(summary_rows), width="stretch", hide_index=True)

    # Download JSON lengkap
    st.download_button(
        "💾 Download JSON Lengkap",
        data=json.dumps(results, indent=2),
        file_name=f"broker_summary_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.json",
        mime="application/json"
    )
