from flask import Flask, render_template, jsonify, request, session
import yfinance as yf
import pandas as pd
import ta
import datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"

PAIRS = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "USDCHF": "USDCHF=X",
    "AUDUSD": "AUDUSD=X",
    "NZDUSD": "NZDUSD=X",
    "USDCAD": "USDCAD=X"
}

TIMEFRAME = "1m"

def get_data(pair):
    df = yf.download(pair, period="1d", interval=TIMEFRAME)
    if df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

def calculate_indicators(df):
    indicators = {}
    indicators["ema8"] = ta.trend.EMAIndicator(df["Close"], 8).ema_indicator().iloc[-1]
    indicators["ema21"] = ta.trend.EMAIndicator(df["Close"], 21).ema_indicator().iloc[-1]
    indicators["macd"] = ta.trend.MACD(df["Close"]).macd().iloc[-1]
    indicators["rsi"] = ta.momentum.RSIIndicator(df["Close"], 14).rsi().iloc[-1]
    indicators["adx"] = ta.trend.ADXIndicator(df["High"], df["Low"], df["Close"], 14).adx().iloc[-1]
    indicators["price"] = df["Close"].iloc[-1]
    return indicators

def generate_signal(ind):
    if (ind["ema8"] > ind["ema21"]
        and ind["macd"] > 0
        and ind["rsi"] > 50
        and ind["adx"] > 15):
        return "BUY → 5m UP"
    elif (ind["ema8"] < ind["ema21"]
          and ind["macd"] < 0
          and ind["rsi"] < 50
          and ind["adx"] > 15):
        return "SELL → 5m DOWN"
    return "NO SIGNAL"

@app.route('/', methods=["GET", "POST"])
def index():
    if request.method == "POST":
        pair_key = request.form.get("pair")
        if pair_key in PAIRS:
            session["current_pair"] = PAIRS[pair_key]
    current_pair = session.get("current_pair", "EURUSD=X")
    df = get_data(current_pair)
    if df is None:
        return "No data available"
    ind = calculate_indicators(df)
    signal = generate_signal(ind)
    return render_template("index.html", indicators=ind, signal=signal, pair=current_pair, pairs=PAIRS.keys())

@app.route('/api/data')
def api_data():
    current_pair = session.get("current_pair", "EURUSD=X")
    df = get_data(current_pair)
    if df is None:
        return jsonify({"error": "No data"})
    ind = calculate_indicators(df)
    signal = generate_signal(ind)
    return jsonify({"indicators": ind, "signal": signal, "pair": current_pair, "time": datetime.datetime.now().strftime("%H:%M:%S")})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
