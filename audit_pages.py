#!/usr/bin/env python3
"""Audit semua halaman: ekstrak widget input (parameter) tiap halaman."""
import ast, glob, os, csv
from collections import defaultdict

PAGES_DIR = "/home/server/idx-super-app/pages"
OUT_CSV = "/home/server/idx-super-app/pages_audit.csv"

INPUT_WIDGETS = {
    "text_input", "text_area", "number_input", "date_input", "time_input",
    "selectbox", "multiselect", "radio", "checkbox", "toggle", "slider",
    "select_slider", "file_uploader", "color_picker", "chat_input",
    "segmented_control", "pills", "camera_input",
}
ACTION_WIDGETS = {"button", "form_submit_button", "download_button", "link_button"}

def lit(node):
    try:
        s = repr(ast.literal_eval(node))
    except Exception:
        s = ast.unparse(node)
    return s if len(s) <= 60 else s[:57] + "..."

rows = []
for path in sorted(glob.glob(os.path.join(PAGES_DIR, "*.py"))):
    name = os.path.basename(path)
    if name.startswith("_") or name.startswith("."):
        continue
    try:
        tree = ast.parse(open(path, encoding="utf-8", errors="ignore").read())
    except SyntaxError as e:
        rows.append({"page": name, "kind": "SYNTAX_ERROR", "widget": "", "label": str(e), "default": "", "key": ""})
        continue

    widgets = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if not (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "st"):
            continue
        w = f.attr
        if w not in INPUT_WIDGETS and w not in ACTION_WIDGETS:
            continue

        label, default, key = "", "", ""
        if node.args:
            label = lit(node.args[0])
        # number_input(label, min, max, value)
        if w == "number_input" and len(node.args) >= 4:
            default = lit(node.args[3])
        for kw in node.keywords:
            if kw.arg == "label": label = lit(kw.value)
            elif kw.arg == "value": default = lit(kw.value)
            elif kw.arg == "key": key = lit(kw.value)
        kind = "INPUT" if w in INPUT_WIDGETS else "ACTION"
        widgets.append((kind, w, label, default, key))

    if not widgets:
        rows.append({"page": name, "kind": "-", "widget": "-",
                     "label": "(tidak ada widget)", "default": "", "key": ""})
    else:
        for kind, w, label, default, key in widgets:
            rows.append({"page": name, "kind": kind, "widget": w,
                         "label": label, "default": default, "key": key})

with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["page","kind","widget","label","default","key"])
    wr.writeheader(); wr.writerows(rows)

by_page = defaultdict(list)
for r in rows: by_page[r["page"]].append(r)

print(f"{'PAGE':<58} {'#IN':<4} PARAMETER")
print("-" * 140)
for page in sorted(by_page):
    inputs = [r for r in by_page[page] if r["kind"] == "INPUT"]
    params = ", ".join((r["label"].strip("'\"") or r["key"].strip("'\"") or r["widget"]) for r in inputs)
    print(f"{page[:56]:<58} {len(inputs):<4} {params[:90]}")

print(f"\n📄 Detail lengkap (CSV): {OUT_CSV}")
print("   Buka di Excel / LibreOffice untuk tabel lengkap per widget.")
