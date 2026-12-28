"""Debug script — print ke stderr untuk lihat dijalankan atau tidak."""
import sys
print("SCRIPT LOADED", file=sys.stderr)

from pynecore.lib import script, close, ta, plot, color

@script.indicator("RSI Debug", overlay=False)
def main(length=14):
    print("MAIN CALLED", file=sys.stderr)
    rsi_value = ta.rsi(close, length)
    print(f"RSI computed: {type(rsi_value)}", file=sys.stderr)
    plot(rsi_value, "RSI", color=color.blue)
    return {"RSI": rsi_value}
