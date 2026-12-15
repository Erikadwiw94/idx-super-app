import streamlit as st
import ast
import glob
import os
from collections import defaultdict
import pandas as pd

st.set_page_config(page_title="Audit Parameters", layout="wide")
st.title("🔍 Audit Parameter — Semua Halaman Streamlit")
st.markdown("""
Halaman ini memindai **semua file di folder `pages/`** dan mengekstrak
semua **widget input** (`text_input`, `selectbox`, `date_input`, dll)
untuk melihat parameter apa saja yang dianalisa tiap halaman.
""")

PAGES_DIR = "/home/server/idx-super-app/pages"

INPUT_WIDGETS = {
    "text_input", "text_area", "number_input", "date_input", "time_input",
    "selectbox", "multiselect", "radio", "checkbox", "toggle", "slider",
    "select_slider", "file_uploader", "color_picker", "chat_input",
    "segmented_control", "pills", "camera_input",
}
ACTION_WIDGETS = {"button", "form_submit_button", "download_button", "link_button"}
OTHER_CALLS = {"iframe", "components.iframe", "link_button"}


def lit(node):
    try:
        s = repr(ast.literal_eval(node))
    except Exception:
        try:
            s = ast.unparse(node)
        except Exception:
            s = "?"
    return s if len(s) <= 80 else s[:77] + "..."


def parse_page(path):
    """Return list of dicts: {kind, widget, label, default, key}."""
    name = os.path.basename(path)
    try:
        src = open(path, encoding="utf-8", errors="ignore").read()
        tree = ast.parse(src)
    except SyntaxError as e:
        return [{"kind": "SYNTAX_ERROR", "widget": "", "label": f"Line {e.lineno}: {e.msg}",
                 "default": "", "key": ""}]
    except Exception as e:
        return [{"kind": "ERROR", "widget": "", "label": str(e), "default": "", "key": ""}]

    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        w = None
        # Kasus 1: st.<widget>(...)
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "st":
            w = f.attr
        # Kasus 2: components.<widget>(...) — from streamlit.components.v1 import components
        elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "components":
            w = f.attr
        # Kasus 3: st.components.v1.<widget>(...)
        elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Attribute):
            w = f.attr
        # Kasus 4: iframe(...) — from streamlit.components.v1 import iframe
        elif isinstance(f, ast.Name) and f.id in ("iframe", "html"):
            w = f.id
        else:
            continue

        if w not in INPUT_WIDGETS and w not in ACTION_WIDGETS and w != "iframe":
            continue

        label, default, key = "", "", ""
        if node.args:
            label = lit(node.args[0])
        if w == "number_input" and len(node.args) >= 4:
            default = lit(node.args[3])
        for kw in node.keywords:
            if kw.arg == "label":
                label = lit(kw.value)
            elif kw.arg == "value":
                default = lit(kw.value)
            elif kw.arg == "key":
                key = lit(kw.value)

        kind = "INPUT" if w in INPUT_WIDGETS else ("IFRAME" if w == "iframe" else "ACTION")
        found.append({"kind": kind, "widget": w, "label": label,
                      "default": default, "key": key})

    if not found:
        found.append({"kind": "-", "widget": "-", "label": "(tidak ada widget)",
                      "default": "", "key": ""})
    return found


# === SCAN ===
@st.cache_data(ttl=60)
def scan_all():
    rows = []
    for path in sorted(glob.glob(os.path.join(PAGES_DIR, "*.py"))):
        name = os.path.basename(path)
        if name.startswith("_") or name.startswith("."):
            continue
        for item in parse_page(path):
            rows.append({"page": name, **item})
    return pd.DataFrame(rows)


with st.spinner("Memindai semua halaman..."):
    df_all = scan_all()

if df_all.empty:
    st.warning("Tidak ada file halaman yang ditemukan.")
    st.stop()

# === RINGKASAN ===
st.markdown("---")
st.subheader("📊 Ringkasan")

total_pages = df_all["page"].nunique()
pages_with_input = df_all[df_all["kind"] == "INPUT"]["page"].nunique()
pages_with_iframe = df_all[df_all["kind"] == "IFRAME"]["page"].nunique()
pages_no_widget = df_all[df_all["kind"] == "-"]["page"].nunique()
pages_error = df_all[df_all["kind"].isin(["SYNTAX_ERROR", "ERROR"])]["page"].nunique()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("📄 Total Halaman", total_pages)
c2.metric("🎛️ Ada Input", pages_with_input)
c3.metric("🖼️ Ada Iframe", pages_with_iframe)
c4.metric("📋 Statis (no widget)", pages_no_widget)
c5.metric("❌ Error", pages_error)

# === FILTER ===
st.markdown("---")
st.subheader("🔎 Filter & Cari")

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    search = st.text_input("🔍 Cari nama halaman / label / widget:",
                           placeholder="misal: ticker, BBCA, date_input, OBV")
with col2:
    kind_filter = st.multiselect("Filter tipe:", ["INPUT", "ACTION", "IFRAME", "-", "SYNTAX_ERROR", "ERROR"],
                                  default=["INPUT"])
with col3:
    widget_filter = st.multiselect("Filter widget:",
                                    options=sorted(df_all[df_all["kind"] == "INPUT"]["widget"].unique().tolist()),
                                    default=[])

df = df_all.copy()
if search:
    q = search.lower()
    mask = (
        df["page"].str.lower().str.contains(q, na=False) |
        df["label"].str.lower().str.contains(q, na=False) |
        df["widget"].str.lower().str.contains(q, na=False) |
        df["key"].str.lower().str.contains(q, na=False)
    )
    df = df[mask]
if kind_filter:
    df = df[df["kind"].isin(kind_filter)]
if widget_filter:
    df = df[df["widget"].isin(widget_filter)]

# === TABEL UTAMA ===
st.markdown("---")
st.subheader(f"📋 Detail Parameter ({len(df)} baris)")

st.dataframe(
    df[["page", "kind", "widget", "label", "default", "key"]],
    use_container_width=True,
    width="stretch",
    height=500,
    column_config={
        "page": st.column_config.TextColumn("📄 Halaman", width="medium"),
        "kind": st.column_config.TextColumn("Tipe", width="small"),
        "widget": st.column_config.TextColumn("Widget", width="small"),
        "label": st.column_config.TextColumn("Label", width="large"),
        "default": st.column_config.TextColumn("Default", width="medium"),
        "key": st.column_config.TextColumn("Key", width="medium"),
    },
)

# === GROUP BY PAGE (ringkasan) ===
st.markdown("---")
st.subheader("📄 Ringkasan Per Halaman")

summary = []
for page, group in df.groupby("page"):
    inputs = group[group["kind"] == "INPUT"]
    params = []
    for _, r in inputs.iterrows():
        lbl = r["label"].strip("'\"") or r["key"].strip("'\"") or r["widget"]
        params.append(lbl)
    summary.append({
        "page": page,
        "n_inputs": len(inputs),
        "n_actions": len(group[group["kind"] == "ACTION"]),
        "n_iframe": len(group[group["kind"] == "IFRAME"]),
        "params": ", ".join(params) if params else "—",
    })

df_sum = pd.DataFrame(summary).sort_values("n_inputs", ascending=False)

st.dataframe(
    df_sum,
    use_container_width=True,
    width="stretch",
    height=400,
    column_config={
        "page": st.column_config.TextColumn("📄 Halaman", width="medium"),
        "n_inputs": st.column_config.NumberColumn("Input", width="small"),
        "n_actions": st.column_config.NumberColumn("Aksi", width="small"),
        "n_iframe": st.column_config.NumberColumn("Iframe", width="small"),
        "params": st.column_config.TextColumn("Parameter", width="large"),
    },
)

# === PIE/COUNT WIDGET ===
st.markdown("---")
c_l, c_r = st.columns(2)
with c_l:
    st.subheader("📊 Distribusi Widget")
    widget_counts = df[df["kind"] == "INPUT"]["widget"].value_counts()
    if not widget_counts.empty:
        st.bar_chart(widget_counts)
    else:
        st.info("Tidak ada widget input.")

with c_r:
    st.subheader("📊 Distribusi Tipe")
    kind_counts = df_all["kind"].value_counts()
    st.bar_chart(kind_counts)

# === EXPORT ===
st.markdown("---")
st.subheader("💾 Export")
csv = df_all.to_csv(index=False).encode("utf-8")
st.download_button(
    "📥 Download CSV (Semua Parameter)",
    data=csv,
    file_name="pages_audit.csv",
    mime="text/csv",
)

st.caption("💡 Halaman ini di-scan setiap 60 detik (cache). Refresh untuk hasil terbaru.")
