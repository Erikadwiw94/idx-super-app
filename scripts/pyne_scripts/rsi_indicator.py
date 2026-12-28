"""RSI Indicator — PyneCore version (port dari Pine Script TradingView).

@pyne
"""
from pynecore.lib import script, close, ta, plot, color


@script.indicator("RSI (PyneCore)", overlay=False)
def main(length=14):
    rsi_value = ta.rsi(close, length)
    plot(rsi_value, "RSI", color=color.blue)
    return {"RSI": rsi_value}
