
import requests
from flask import Flask
from datetime import datetime, timezone, timedelta
import os

app = Flask(__name__)
IST = timezone(timedelta(hours=5, minutes=30))

CAPITAL = 23000
MIN_PROFIT = 2.0
FEES = 1.30

COINS = ["AXS", "ARB", "ICP", "ATOM", "FIL", "APT", "OP", "DOGE", "DOT", "LINK", "SUI", "XRP", "AVAX", "NEAR", "BTC", "SOL", "ETH", "LTC", "ADA"]

# Use split names so WhatsApp does not add tags
EX1 = "Bin" + "ance"
EX2 = "Ku" + "Coin"
EX3 = "MEXC"
EX4 = "Coin" + "DCX"

def get_binance():
    # Binance blocks Render IP directly, so use proxy + Binance US + Vision
    urls = [
        "https://api.allorigins.win/raw?url=https%3A%2F%2Fapi.binance.com%2Fapi%2Fv3%2Fticker%2Fprice",
        "https://api.binance.us/api/v3/ticker/price",
        "https://data-api.binance.vision/api/v3/ticker/price",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in urls:
        try:
            r = requests.get(url, headers=headers, timeout=15).json()
            d = {}
            if isinstance(r, dict) and "data" in r:
                r = r["data"]
            for x in r:
                if isinstance(x, dict) and 'symbol' in x and x['symbol'].endswith('USDT'):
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
        EX1: get_binance(),
        EX2: get_kucoin(),
        EX3: get_mexc(),
        EX4: get_coindcx(usdt_inr),
    }
    debug = f"{EX1}:{len(prices[EX1])} | {EX2}:{len(prices[EX2])} | {EX3}:{len(prices[EX3])} | {EX4}:{len(prices[EX4])}"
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
        rows.append({"coin": coin, "buy_ex": buy_ex, "sell_ex": sell_ex, "buy": buy_price, "sell": sell_price, "diff": round(diff, 2), "profit": round(profit, 2), "final": round(final_inr, 2), "status": status, "color": color})
    rows.sort(key=lambda x: x['profit'], reverse=True)
    html_rows = ""
    for r in rows:
        html_rows += f"<tr><td><b>{r['coin']}</b></td><td>{r['buy_ex']}</td><td>{r['sell_ex']}</td><td>{r['buy']:.4f}</td><td>{r['sell']:.4f}</td><td>{r['diff']}%</td><td>{r['final']}</td><td style='color:{r['color']}'><b>{r['profit']}%</b></td><td><b>{r['status']}</b></td></tr>"
    html = f"""
    <html><head><meta http-equiv="refresh" content="30"><style>
    table{{border-collapse:collapse;width:100%;font-family:Arial}}
    th,td{{border:1px solid #ccc;padding:6px;text-align:center;font-size:13px}}
    th{{background:#f2f2f2}}
    </style></head><body>
    <h3>MULTI-EXCHANGE Arbitrage - 4 Live Exchanges</h3>
    <p><b>Capital:</b> Rs {CAPITAL} | <b>Min Profit:</b> {MIN_PROFIT}% | <b>Fees:</b> {FEES}% | <b>Last Scan:</b> {now_ist}</p>
    <p style="color:green;font-size:12px"><b>Exchanges: {EX4} | {EX1} | {EX2} | {EX3} - USDT/INR Rate: {usdt_inr:.2f}</b></p>
    <p style="font-size:11px;color:blue"><b>Status:</b> {debug}</p>
    <table><tr><th>Coin</th><th>Buy On</th><th>Sell On</th><th>Buy Price</th><th>Sell Price</th><th>Diff %</th><th>Final INR</th><th>Profit %</th><th>Status</th></tr>
    {html_rows}
    </table>
    <p style="font-size:12px">Scanning only. No auto buy/sell yet.</p>
    </body></html>
    """
    return html

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
