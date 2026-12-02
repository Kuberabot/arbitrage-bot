import requests
from flask import Flask
from datetime import datetime, timezone, timedelta
import os

app = Flask(__name__)

# --- TIMEZONE FIX - IST ---
IST = timezone(timedelta(hours=5, minutes=30))

CAPITAL = 23000  # Rs - Your Capital
MIN_PROFIT = 2.0
FEES = 1.30  # % total buy + sell + transfer

COINS = ["AXS", "ARB", "ICP", "ATOM", "FIL", "APT", "OP", "DOGE", "DOT", "LINK", "SUI", "XRP", "AVAX", "NEAR", "BTC", "SOL", "ETH", "LTC", "ADA"]

def get_binance():
    # 【entity-Binance¦canonical_name=Binance】 blocks US servers (Render is in US) - Use Vision API that works everywhere
    urls = [
        "https://data-api.binance.vision/api/v3/ticker/price",
        "https://api1.binance.com/api/v3/ticker/price",
        "https://api.binance.com/api/v3/ticker/price",
    ]
    for url in urls:
        try:
            r = requests.get(url, timeout=10).json()
            d = {}
            for x in r:
                if x['symbol'].endswith('USDT'):
                    coin = x['symbol'].replace('USDT', '')
                    if coin in COINS:
                        d[coin] = float(x['price'])
            if len(d) > 5:
                return d
        except:
            continue
    return {}

def get_kucoin():
    try:
        r = requests.get("https://api.kucoin.com/api/v1/market/allTickers", timeout=10).json()
        d = {}
        for x in r['data']['ticker']:
            if x['symbol'].endswith('-USDT'):
                coin = x['symbol'].replace('-USDT', '')
                if coin in COINS:
                    d[coin] = float(x['last'])
        return d
    except:
        return {}

def get_mexc():
    try:
        r = requests.get("https://api.mexc.com/api/v3/ticker/price", timeout=10).json()
        d = {}
        for x in r:
            if x['symbol'].endswith('USDT'):
                coin = x['symbol'].replace('USDT', '')
                if coin in COINS:
                    d[coin] = float(x['price'])
        return d
    except:
        return {}

def get_usdt_inr_rate():
    # Get REAL USDT price in INR from 【entity-CoinDCX¦canonical_name=CoinDCX】, not fixed 89
    try:
        r = requests.get("https://api.coindcx.com/exchange/ticker", timeout=10).json()
        for x in r:
            if x['market'] == 'USDTINR':
                return float(x['last_price'])
    except:
        pass
    return 102.0

def get_coindcx(usdt_inr):
    try:
        r = requests.get("https://api.coindcx.com/exchange/ticker", timeout=10).json()
        d = {}
        for x in r:
            # 【entity-CoinDCX¦canonical_name=CoinDCX】 gives INR pairs like AXSINR
            if x['market'].endswith('INR'):
                coin = x['market'].replace('INR', '')
                if coin in COINS:
                    d[coin] = float(x['last_price']) / usdt_inr
        return d
    except:
        return {}

@app.route("/")
def home():
    now_ist = datetime.now(IST).strftime("%d %b %Y %I:%M %p IST")

    usdt_inr = get_usdt_inr_rate()

    prices = {
        "【entity-Binance¦canonical_name=Binance】": get_binance(),
        "【entity-KuCoin¦canonical_name=KuCoin】": get_kucoin(),
        "MEXC": get_mexc(),
        "【entity-CoinDCX¦canonical_name=CoinDCX】": get_coindcx(usdt_inr),
    }

    # Debug: Show how many coins each exchange returned
    debug = f"【entity-Binance¦canonical_name=Binance】:{len(prices['【entity-Binance¦canonical_name=Binance】'])} | 【entity-KuCoin¦canonical_name=KuCoin】:{len(prices['KuCoin'])} | MEXC:{len(prices['MEXC'])} | CoinDCX:{len(prices['CoinDCX'])}"

    rows = []
    for coin in COINS:
        available = [(ex, prices[ex][coin]) for ex in prices if coin in prices[ex]]
        if len(available) < 2:
            continue
        available.sort(key=lambda x: x[1])
        buy_ex, buy_price = available[0]
        sell_ex, sell_price = available[-1]

        diff = ((sell_price - buy_price) / buy_price) * 100
        profit = diff - FEES
        final_inr = CAPITAL + (CAPITAL * profit / 100)

        status = "PROFIT - TRADE" if profit >= MIN_PROFIT else "SKIP"
        color = "green" if profit >= MIN_PROFIT else "red"

        rows.append({
            "coin": coin,
            "buy_ex": buy_ex,
            "sell_ex": sell_ex,
            "buy": buy_price,
            "sell": sell_price,
            "diff": round(diff, 2),
            "profit": round(profit, 2),
            "final": round(final_inr, 2),
            "status": status,
            "color": color
        })

    rows.sort(key=lambda x: x['profit'], reverse=True)

    html_rows = ""
    for r in rows:
        html_rows += f"<tr><td><b>{r['coin']}</b></td><td>{r['buy_ex']}</td><td>{r['sell_ex']}</td><td>{r['buy']:.4f}</td><td>{r['sell']:.4f}</td><td>{r['diff']}%</td><td>{r['final']}</td
