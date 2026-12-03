import requests
import time
import threading
import os
from flask import Flask, jsonify
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

TRADE_AMOUNT_USD = 260
MIN_DEPTH_USD = 50  # FIX: Was 260, now 50 - just need some depth
BUY_FEE = 0.10
SELL_FEE = 0.10
MIN_NET_PROFIT = 0.50

# FIX: Only 12 coins for speed. Add more later.
COINS = ["AXS","APT","BTC","ETH","SOL","DOGE","XRP","ADA","LINK","LTC","NEAR","DOT"]
HEADERS = {"User-Agent": "Mozilla/5.0"}
TIMEOUT = 3  # FIX: Was 5, now 3 = faster timeout

LATEST_DATA = {"updated_at": "Starting...", "data": [], "debug": ""}

def get_binance(symbol):
    try:
        url = f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        return {"exchange": " 【entity-Binance¦canonical_name=Binance】", "bid": float(d["bidPrice"]), "ask": float(d["askPrice"]), "bid_qty": float(d["bidQty"]), "ask_qty": float(d["askQty"])}
    except: return None

def get_coindcx(symbol):
    try:
        url = f"https://public.coindcx.com/market_data/orderbook?pair=I-{symbol}_USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()
        if "bids" in r and len(r["bids"]) > 0:
            return {"exchange": " 【entity-CoinDCX¦canonical_name=CoinDCX】", "bid": float(r["bids"][0][0]), "ask": float(r["asks"][0][0]), "bid_qty": float(r["bids"][0][1]), "ask_qty": float(r["asks"][0][1])}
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
        return {"exchange": "【entity-KuCoin¦canonical_name=KuCoin】", "bid": float(d["bestBid"]), "ask": float(d["bestAsk"]), "bid_qty": float(d["bestBidSize"]), "ask_qty": float(d["bestAskSize"])}
    except: return None

def get_bybit(symbol):
    try:
        url = f"https://api.bybit.com/v5/market/tickers?category=spot&symbol={symbol}USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()["result"]["list"][0]
        return {"exchange": " 【entity-Bybit¦canonical_name=Bybit】", "bid": float(d["bid1Price"]), "ask": float(d["ask1Price"]), "bid_qty": float(d["bid1Size"]), "ask_qty": float(d["ask1Size"])}
    except: return None

def get_okx(symbol):
    try:
        url = f"https://www.okx.com/api/v5/market/ticker?instId={symbol}-USDT"
        d = requests.get(url, headers=HEADERS, timeout=TIMEOUT).json()["data"][0]
        return {"exchange": " 【entity-OKX¦canonical_name=OKX】", "bid": float(d["bidPx"]), "ask": float(d["askPx"]), "bid_qty": float(d["bidSz"]), "ask_qty": float(d["askSz"])}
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

def fetch_one_coin(coin):
    # Fetch all 8 exchanges for 1 coin in parallel
    with ThreadPoolExecutor(max_workers=8) as ex:
        prices = [r for r in ex.map(lambda fn: fn(coin), ALL) if r]
    if len(prices) < 2:
        return None
    best = None
    best_net = -999
    for buy in prices:
        for sell in prices:
            if buy["exchange"] == sell["exchange"]:
                continue
            buy_depth = buy["ask_qty"] * buy["ask"]
            sell_depth = sell["bid_qty"] * sell["bid"]
            if buy_depth < MIN_DEPTH_USD or sell_depth < MIN_DEPTH_USD:
                continue
            gross = (sell["bid"] - buy["ask"]) / buy["ask"] * 100
            net = gross - BUY_FEE - SELL_FEE
            if net > best_net:
                best_net = net
                best = {"coin": coin, "buy_at": buy["exchange"], "buy_price": buy["ask"], "sell_at": sell["exchange"], "sell_price": sell["bid"], "gross_pct": round(gross, 2), "net_pct": round(net, 2), "profit_usd": round(TRADE_AMOUNT_USD * net / 100, 2), "profit_inr": round(TRADE_AMOUNT_USD * net / 100 * 88, 2), "signal": "TRADE ✅" if net >= MIN_NET_PROFIT else "SKIP ❌", "exchanges_found": len(prices)}
    return best

def fetch_loop():
    while True:
        try:
            start = time.time()
            # FIX: Fetch ALL coins in parallel, not one by one
            with ThreadPoolExecutor(max_workers=12) as ex:
                results = list(ex.map(fetch_one_coin, COINS))
            all_results = [r for r in results if r]
            all_results.sort(key=lambda x: x["net_pct"], reverse=True)
            LATEST_DATA["data"] = all_results
            LATEST_DATA["updated_at"] = time.strftime("%H:%M:%S")
            LATEST_DATA["debug"] = f"Scan took {round(time.time()-start,1)}s | Found {len(all_results)}/{len(COINS)} coins"
            print(LATEST_DATA["debug"])
        except Exception as e:
            print("Loop error:", e)
        time.sleep(10)

threading.Thread(target=fetch_loop, daemon=True).start()

@app.route("/")
def home():
    html = f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{font-family:Arial; padding:10px;}} table{{width:100%; border-collapse:collapse; font-size:13px;}} th,td{{border:1px solid #ddd; padding:6px; text-align:center;}} th{{background:#111; color:#fff;}} .trade{{background:#d4edda; font-weight:bold;}}</style></head><body>
    <h2>Arbitrage Bot Live - {LATEST_DATA['updated_at']}</h2>
    <p>Capital: Rs 23000 (~$260) | Fees: 0.2% | Min Profit: {MIN_NET_PROFIT}% | Depth: ${MIN_DEPTH_USD}</p>
    <p>{LATEST_DATA.get('debug','')}</p>
    <table><tr><th>Coin</th><th>Buy</th><th>Buy Price</th><th>Sell</th><th>Sell Price</th><th>Net %</th><th>Profit INR</th><th>Signal</th></tr>
    """
    for r in LATEST_DATA["data"]:
        cls = "trade" if "TRADE" in r["signal"] else ""
        html += f"<tr class='{cls}'><td><b>{r['coin']}</b></td><td>{r['buy_at']}</td><td>{r['buy_price']}</td><td>{r['sell_at']}</td><td>{r['sell_price']}</td><td>{r['net_pct']}%</td><td>Rs {r['profit_inr']}</td><td>{r['signal']}</td></tr>"
    html += "</table><p>Auto-refresh 10 sec</p><script>setTimeout(()=>location.reload(),10000)</script></body></html>"
    return html

@app.route("/api")
def api():
    return jsonify(LATEST_DATA)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
