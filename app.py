import streamlit as st
import pandas as pd
import yfinance as yf
import numpy as np

st.title("Mid-Cap Stock Screener: 7-Point Breakout System")

tickers = ["AEO", "BLDR", "FND", "HUBG", "SMCI", "TPX", "TOL", "WEN", "WOLF", "ZUMZ"]

def calculate_metrics(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="6mo")
        info = stock.info

        if hist.empty or "Close" not in hist or "Volume" not in hist:
            return None

        close = hist["Close"]
        volume = hist["Volume"]

        momentum = (close[-1] - close[0]) / close[0]
        score1 = 1 if momentum > 0.15 else 0

        vol_ratio = volume[-1] / volume[-20:].mean()
        score2 = 1 if vol_ratio > 1.5 else 0

        delta = close.diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        avg_gain = gain.rolling(window=14).mean()
        avg_loss = loss.rolling(window=14).mean()
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        score3 = 1 if rsi.iloc[-1] < 70 and rsi.iloc[-1] > 30 else 0

        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        score4 = 1 if macd.iloc[-1] > signal.iloc[-1] else 0

        earnings_growth = info.get("earningsQuarterlyGrowth", 0)
        score5 = 1 if earnings_growth and earnings_growth > 0.1 else 0

        inst_own = info.get("heldPercentInstitutions", 0)
        score6 = 1 if inst_own and inst_own > 0.5 else 0

        short_ratio = info.get("shortRatio", 0)
        score7 = 1 if short_ratio and short_ratio < 5 else 0

        total_score = score1 + score2 + score3 + score4 + score5 + score6 + score7

        return {
            "Ticker": ticker,
            "Momentum": round(momentum, 2),
            "Volume Surge": round(vol_ratio, 2),
            "RSI": round(rsi.iloc[-1], 2),
            "MACD > Signal": bool(score4),
            "Earnings Growth": round(earnings_growth, 2) if earnings_growth else "N/A",
            "Institutional Ownership": round(inst_own, 2) if inst_own else "N/A",
            "Short Ratio": round(short_ratio, 2) if short_ratio else "N/A",
            "Score": total_score
        }

    except Exception as e:
        st.warning(f"{ticker} skipped due to error: {e}")
        return None

# ✅ Safe loop with validation
results = []
for ticker in tickers:
    metrics = calculate_metrics(ticker)
    if metrics and isinstance(metrics, dict) and "Score" in metrics:
        results.append(metrics)

# ✅ Build DataFrame only if results are valid
if results:
    df = pd.DataFrame(results)

    if "Score" in df.columns:
        df = df.sort_values(by="Score", ascending=False)
        st.subheader("Screened Mid-Cap Stocks")
        st.dataframe(df)
    else:
        st.error("No 'Score' column found in results. Check metric logic.")
else:
    st.error("No valid data returned. Please check tickers or try again later.")
