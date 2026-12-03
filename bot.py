import requests
import time
import threading
import os
from flask import Flask, jsonify
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

# ================= CONFIG =================
# We trade with Rs 23000 = ~ $260
TRADE_AMOUNT_USD = 260
MIN_NET_PROFIT = 0.50  # Only show if net profit > 0.50% after fees
BUY_FEE = 0.10  # 0.1%
SELL_FEE = 0.10 # 0.1%

COINS = ["AXS","APT","BTC","ETH","SOL","DOGE","XRP","ADA","LINK","LTC","NEAR","DOT","ATOM","OP","ARB","FIL","SUI","AVAX","ETC","PEPE","SHIB","TRX","MATIC","LDO","GRT","AAVE","UNI","TIA","SEI","STRK"]
HEADERS = {"User-Agent": "Mozilla/5.0"}
TIMEOUT = 5

LATEST_DATA = {"updated_at": "Starting...", "data": [], "all": []}

# ================= EXCHANGE FETCHERS (LIVE BOOK TICKER ONLY) =================

def get_binance(symbol):
    try:
        url = f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        return {"exchange": "【entity-Binance¦canonical_name=Binance】", "bid": float(d["bidPrice"]), "ask": float(d["askPrice"]), "bid_qty": float(d["bidQty"]), "ask_qty": float(d["askQty"])}
    except: return None

def get_coindcx(symbol):
    # 【entity-CoinDCX¦canonical_name=CoinDCX】 has 2 pairs: USDT pair and INR pair. We try USDT first, then INR
    try:
        # 1. USDT Pair
        url = f"https://public.coindcx.com/market_data/orderbook?pair=I-{symbol}_USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        if "bids" in r and len(r["bids"]) > 0:
            return {"exchange": "【entity-CoinDCX¦canonical_name=CoinDCX】", "bid": float(r["bids"][0][0]), "ask": float(r["asks"][0][0]), "bid_qty": float(r["bids"][0][1]), "ask_qty": float(r["asks"][0][1])}
    except: pass
    try:
        # 2. INR Pair - Convert INR to USD (USDT ~ 88 INR)
        url2 = f"https://public.coindcx.com/market_data/orderbook?pair=I-{symbol}_INR"
        r2 = requests.get(url2, headers=HEADERS, timeout=TIMEOUT).json()
        if "bids" in r2 and len(r2["bids"]) > 0:
            # Get USDT/INR rate for conversion
            usdt_inr = requests.get("https://public.coindcx.com/market_data/orderbook?pair=I-USDT_INR", headers=HEADERS, timeout=TIMEOUT).json()
            inr_rate = float(usdt_inr["bids"][0][0])  # e.g. 88.5
            bid_usd = float(r2["bids"][0][0]) / inr_rate
            ask_usd = float(r2["asks"][0][0]) / inr_rate
            return {"exchange": "CoinDCX-INR", "bid": bid_usd, "ask": ask_usd, "bid_qty": float(r2["bids"][0][1]), "ask_qty": float(r2["asks"][0][1])}
    except: pass
    return None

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
        return {"exchange": "KuCoin", "bid": float(d["bestBid"]), "ask": float(d["bestAsk"]), "bid_qty": float(d["bestBidSize"]), "ask_qty": float(d["bestAskSize"])}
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

# ================= ARBITRAGE LOGIC =================

def find_best_arbitrage(coin, prices):
    best = None
    best_net = -999

    for buy in prices:
        for sell in prices:
            # FIX 1: Skip same exchange
            if buy["exchange"] == sell["exchange"]:
                continue

            # FIX 2: Depth Check - Is there Rs 23000 worth at that price?
            # Ask value = ask_qty * ask price. Must be > TRADE_AMOUNT
            buy_depth_usd = buy["ask_qty"] * buy["ask"]
            sell_depth_usd = sell["bid_qty"] * sell["bid"]
            if buy_depth_usd < TRADE_AMOUNT_USD or sell_depth_usd < TRADE_AMOUNT_USD:
                continue

            # FIX 3: Net profit after fees
            gross = (sell["bid"] - buy["ask"]) / buy["ask"] * 100
            net = gross - BUY_FEE - SELL_FEE

            if net > best_net:
                best_net = net
                best = {
                    "coin": coin,
                    "buy_at": buy["exchange"],
                    "buy_price": buy["ask"],
                    "buy_depth": round(buy_depth_usd, 2),
                    "sell_at": sell["exchange"],
                    "sell_price": sell["bid"],
                    "sell_depth": round(sell_depth_usd, 2),
                    "gross_pct": round(gross, 2),
                    "net_pct": round(net, 2),
                    "profit_usd": round(TRADE_AMOUNT_USD * net / 100, 2),
                    "profit_inr": round(TRADE_AMOUNT_USD * net / 100 * 88, 2),
                    "signal": "TRADE ✅" if net >= MIN_NET_PROFIT else "SKIP ❌"
                }
    return best

def fetch_loop():
    while True:
        try:
            all_results = []
            for coin in COINS:
                with ThreadPoolExecutor(max_workers=8) as ex:
                    prices = [r for r in ex.map(lambda fn: fn(coin), ALL) if r]
                if len(prices) >= 2:
                    best = find_best_arbitrage(coin, prices)
                    if best:
                        all_results.append(best)
            # Sort by net profit - best first
            all_results.sort(key=lambda x: x["net_pct"], reverse=True)
            LATEST_DATA["data"] = all_results
            LATEST_DATA["updated_at"] = time.strftime("%H:%M:%S")
            print(f"Updated {LATEST_DATA['updated_at']} - {len(all_results)} coins")
        except Exception as e:
            print("Loop error:", e)
        time.sleep(15)

threading.Thread(target=fetch_loop, daemon=True).start()

# ================= WEB PAGE =================

@app.route("/")
def home():
    html = f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    body{{font-family:Arial; padding:10px;}}
    table{{width:100%; border-collapse:collapse; font-size:13px;}}
    th,td{{border:1px solid #ddd; padding:6px; text-align:center;}}
    th{{background:#111; color:#fff;}}
    .trade{{background:#d4edda; font-weight:bold;}}
    .skip{{background:#f8f9fa;}}
    </style></head><body>
    <h2>Arbitrage Bot Live - {LATEST_DATA['updated_at']}</h2>
    <p>Capital: Rs 23000 (~$260) | Fees: 0.2% | Min Profit: {MIN_NET_PROFIT}% | Depth Check: ON</p>
    <table><tr><th>Coin</th><th>Buy</th><th>Buy Price</th><th>Sell</th><th>Sell Price</th><th>Net %</th><th>Profit INR</th><th>Signal</th></tr>
    """
    for r in LATEST_DATA["data"]:
        cls = "trade" if "TRADE" in r["signal"] else "skip"
        html += f"<tr class='{cls}'><td><b>{r['coin']}</b></td><td>{r['buy_at']}</td><td>{r['buy_price']}</td><td>{r['sell_at']}</td><td>{r['sell_price']}</td><td>{r['net_pct']}%</td><td>Rs {r['profit_inr']}</td><td>{r['signal']}</td></tr>"
    html += "</table><p>Auto-refresh 15 sec</p><script>setTimeout(()=>location.reload(),15000)</script></body></html>"
    return html

@app.route("/api")
def api():
    return jsonify(LATEST_DATA)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
