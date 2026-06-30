import os
import time
import requests
import ccxt
from datetime import datetime
from urllib.parse import quote

# =========================
# CONFIG
# =========================

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

TIMEFRAME = "4h"
LIMIT = 200

EXCHANGES = {
    "B": ccxt.binance(),
    "X": ccxt.bingx(),
    "O": ccxt.okx(),
    "M": ccxt.bybit(),
}

WATCHLIST = ["BTC/USDT", "ETH/USDT"]

sent = set()

# =========================
# TELEGRAM
# =========================

def send(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})


# =========================
# FETCH DATA
# =========================

def get_candles(ex, symbol):
    try:
        return ex.fetch_ohlcv(symbol, timeframe=TIMEFRAME, limit=LIMIT)
    except:
        return None


# =========================
# SIMPLE SNR
# =========================

def snr(candles):
    levels = []
    for i in range(len(candles) - 3):
        c1 = candles[i]
        c2 = candles[i + 1]

        if abs(c1[4] - c2[1]) / c1[4] < 0.0002:
            level = c1[4]

            broken = False
            for j in range(i + 2, len(candles)):
                if candles[j][3] <= level <= candles[j][2]:
                    broken = True
                    break

            if not broken:
                levels.append(level)

    return levels


# =========================
# GAP
# =========================

def gap(candles):
    gaps = []
    for i in range(len(candles) - 1):
        c1 = candles[i]
        c2 = candles[i + 1]

        bull1 = c1[4] > c1[1]
        bull2 = c2[4] > c2[1]

        if bull1 == bull2 and c2[3] > c1[2]:
            gaps.append((c1[2] + c2[3]) / 2)

    return gaps


# =========================
# ANALYSIS
# =========================

def analyze(symbol):
    for code, ex in EXCHANGES.items():

        data = get_candles(ex, symbol)
        if not data:
            continue

        snr_levels = snr(data)
        gap_levels = gap(data)

        if not snr_levels and not gap_levels:
            continue

        score = min(10, 5 + len(snr_levels) + len(gap_levels))

        msg = f"""
🚨 SIGNAL

Symbol: {symbol}
Exchange: {code}
SNR: {len(snr_levels)}
GAP: {len(gap_levels)}
Score: {score}/10
Time: {datetime.utcnow()}
"""

        key = symbol + code

        if key not in sent:
            send(msg)
            sent.add(key)

        return


# =========================
# SCANNER LOOP
# =========================

def run():
    print("Bot running...")

    while True:
        for s in WATCHLIST:
            analyze(s)
            time.sleep(2)

        time.sleep(20)


# =========================
# START
# =========================

if __name__ == "__main__":
    run()
