import requests
import time
import threading
from flask import Flask, jsonify
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

COINS = ["AXS", "APT", "BTC", "ETH", "SOL", "DOGE", "XRP"]
HEADERS = {"User-Agent": "Mozilla/5.0"}
TIMEOUT = 5

# Store latest prices in memory
LATEST_DATA = {"updated_at": "Not started yet", "data": []}

def get_binance(symbol):
    try:
        url = f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        return {"exchange": "【entity-Binance¦canonical_name=Binance】", "bid": float(d["bidPrice"]), "ask": float(d["askPrice"]), "bid_qty": float(d["bidQty"]), "ask_qty": float(d["askQty"])}
    except: return None

def get_coindcx(symbol):
    try:
        url = f"https://public.coindcx.com/market_data/orderbook?pair=I-{symbol}_USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        return {"exchange": "【entity-CoinDCX¦canonical_name=CoinDCX】", "bid": float(d["bids"][0][0]), "ask": float(d["asks"][0][0]), "bid_qty": float(d["bids"][0][1]), "ask_qty": float(d["asks"][0][1])}
    except: return None

def get_mexc(symbol):
    try:
        url = f"https://api.mexc.com/api/v3/ticker/bookTicker?symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        return {"exchange": "MEXC", "bid": float(d["bidPrice"]), "ask": float(d["askPrice"]), "bid_qty": float(d["bidQty"]), "ask_qty": float(d["askQty"])}
    except: return None

def get_kucoin(symbol):
    try:
        url = f"https://api.kucoin.com/api/v1/market/orderbook/level1?symbol={symbol}-USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()["data"]
        return {"exchange": "【entity-KuCoin¦canonical_name=KuCoin】", "bid": float(d["bestBid"]), "ask": float(d["bestAsk"]), "bid_qty": float(d["bestBidSize"]), "ask_qty": float(d["bestAskSize"])}
    except: return None

def get_bybit(symbol):
    try:
        url = f"https://api.bybit.com/v5/market/tickers?category=spot&symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()["result"]["list"][0]
        return {"exchange": "【entity-Bybit¦canonical_name=Bybit】", "bid": float(d["bid1Price"]), "ask": float(d["ask1Price"]), "bid_qty": float(d["bid1Size"]), "ask_qty": float(d["ask1Size"])}
    except: return None

def get_okx(symbol):
    try:
        url = f"https://www.okx.com/api/v5/market/ticker?instId={symbol}-USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()["data"][0]
        return {"exchange": "【entity-OKX¦canonical_name=OKX】", "bid": float(d["bidPx"]), "ask": float(d["askPx"]), "bid_qty": float(d["bidSz"]), "ask_qty": float(d["askSz"])}
    except: return None

def get_gate(symbol):
    try:
        url = f"https://api.gateio.ws/api/v4/spot/order_book?currency_pair={symbol}_USDT&limit=1"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        return {"exchange": "Gate", "bid": float(d["bids"][0][0]), "ask": float(d["asks"][0][0]), "bid_qty": float(d["bids"][0][1]), "ask_qty": float(d["asks"][0][1])}
    except: return None

def get_bitget(symbol):
    try:
        url = f"https://api.bitget.com/api/v2/spot/market/tickers?symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()["data"][0]
        return {"exchange": "Bitget", "bid": float(d["bidPr"]), "ask": float(d["askPr"]), "bid_qty": float(d["bidSz"]), "ask_qty": float(d["askSz"])}
    except: return None

ALL = [get_binance, get_coindcx, get_mexc, get_kucoin, get_bybit, get_okx, get_gate, get_bitget]

def fetch_loop():
    while True:
        try:
            all_results = []
            for coin in COINS:
                with ThreadPoolExecutor(max_workers=8) as ex:
                    prices = [r for r in ex.map(lambda fn: fn(coin), ALL) if r]
                if len(prices) >= 2:
                    cheapest = min(prices, key=lambda x: x["ask"])
                    costliest = max(prices, key=lambda x: x["bid"])
                    diff = (costliest["bid"] - cheapest["ask"]) / cheapest["ask"] * 100
                    all_results.append({"coin": coin, "buy_at": cheapest["exchange"], "buy_price": cheapest["ask"], "sell_at": costliest["exchange"], "sell_price": costliest["bid"], "diff_pct": round(diff, 2), "all_prices": prices})
            LATEST_DATA["data"] = all_results
            LATEST_DATA["updated_at"] = time.strftime("%H:%M:%S")
        except Exception as e:
            print("Loop error:", e)
        time.sleep(15)

# Start background loop
threading.Thread(target=fetch_loop, daemon=True).start()

@app.route("/")
def home():
    html = f"<h2>Arbitrage Bot Live - Updated {LATEST_DATA['updated_at']}</h2><table border=1><tr><th>Coin</th><th>Buy</th><th>Price</th><th>Sell</th><th>Price</th><th>Diff %</th></tr>"
    for r in LATEST_DATA["data"]:
        html += f"<tr><td>{r['coin']}</td><td>{r['buy_at']}</td><td>{r['buy_price']}</td><td>{r['sell_at']}</td><td>{r['sell_price']}</td><td>{r['diff_pct']}%</td></tr>"
    html += "</table><p>Auto-refresh in 15 sec</p><script>setTimeout(()=>location.reload(),15000)</script>"
    return html

@app.route("/api")
def api():
    return jsonify(LATEST_DATA)

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
