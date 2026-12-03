import requests
import time
from concurrent.futures import ThreadPoolExecutor

# ================= CONFIG =================
COINS = ["AXS", "APT", "BTC", "ETH", "SOL", "DOGE", "XRP", "ADA", "LINK", "LTC", "NEAR", "DOT", "ATOM", "OP", "ARB", "FIL", "SUI", "AVAX", "ETC"]
TIMEOUT = 5

HEADERS = {"User-Agent": "Mozilla/5.0"}

# ================= 1. 【entity-BINANCE¦canonical_name=Binance】 =================
# Correct: bookTicker = live best bid/ask
def get_binance(symbol):
    # symbol = AXSUSDT
    try:
        url = f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={symbol}USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()
        return {
            "exchange": "【entity-Binance¦canonical_name=Binance】",
            "bid": float(d["bidPrice"]),  # Sell price
            "ask": float(d["askPrice"]),  # Buy price
            "bid_qty": float(d["bidQty"]),
            "ask_qty": float(d["askQty"]),
        }
    except Exception as e:
        return None

# ================= 2. 【entity-COINDCX¦canonical_name=CoinDCX】 =================
# Correct: orderbook, NOT ticker
def get_coindcx(symbol):
    # symbol = AXS
    try:
        url = f"https://public.coindcx.com/market_data/orderbook?pair=I-{symbol}_USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()
        # bids[0] = highest buyer, asks[0] = lowest seller
        bid = float(d["bids"][0][0])
        ask = float(d["asks"][0][0])
        bid_qty = float(d["bids"][0][1])
        ask_qty = float(d["asks"][0][1])
        return {"exchange": "【entity-CoinDCX¦canonical_name=CoinDCX】", "bid": bid, "ask": ask, "bid_qty": bid_qty, "ask_qty": ask_qty}
    except Exception as e:
        return None

# ================= 3. MEXC =================
# Correct: bookTicker
def get_mexc(symbol):
    try:
        url = f"https://api.mexc.com/api/v3/ticker/bookTicker?symbol={symbol}USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()
        return {
            "exchange": "MEXC",
            "bid": float(d["bidPrice"]),
            "ask": float(d["askPrice"]),
            "bid_qty": float(d["bidQty"]),
            "ask_qty": float(d["askQty"]),
        }
    except Exception as e:
        return None

# ================= 4. 【entity-KUCOIN¦canonical_name=KuCoin】 =================
# Correct: orderbook level1
def get_kucoin(symbol):
    try:
        url = f"https://api.kucoin.com/api/v1/market/orderbook/level1?symbol={symbol}-USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()["data"]
        return {
            "exchange": "【entity-KuCoin¦canonical_name=KuCoin】",
            "bid": float(d["bestBid"]),
            "ask": float(d["bestAsk"]),
            "bid_qty": float(d["bestBidSize"]),
            "ask_qty": float(d["bestAskSize"]),
        }
    except Exception as e:
        return None

# ================= 5. 【entity-BYBIT¦canonical_name=BYBIT】 =================
def get_bybit(symbol):
    try:
        url = f"https://api.bybit.com/v5/market/tickers?category=spot&symbol={symbol}USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()["result"]["list"][0]
        return {
            "exchange": "【entity-Bybit¦canonical_name=BYBIT】",
            "bid": float(d["bid1Price"]),
            "ask": float(d["ask1Price"]),
            "bid_qty": float(d["bid1Size"]),
            "ask_qty": float(d["ask1Size"]),
        }
    except Exception as e:
        return None

# ================= 6. 【entity-OKX¦canonical_name=OKX】 =================
def get_okx(symbol):
    try:
        url = f"https://www.okx.com/api/v5/market/ticker?instId={symbol}-USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()["data"][0]
        return {
            "exchange": "【entity-OKX¦canonical_name=OKX】",
            "bid": float(d["bidPx"]),
            "ask": float(d["askPx"]),
            "bid_qty": float(d["bidSz"]),
            "ask_qty": float(d["askSz"]),
        }
    except Exception as e:
        return None

# ================= 7. GATE.IO =================
def get_gate(symbol):
    try:
        url = f"https://api.gateio.ws/api/v4/spot/order_book?currency_pair={symbol}_USDT&limit=1"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()
        return {
            "exchange": "Gate",
            "bid": float(d["bids"][0][0]),
            "ask": float(d["asks"][0][0]),
            "bid_qty": float(d["bids"][0][1]),
            "ask_qty": float(d["asks"][0][1]),
        }
    except Exception as e:
        return None

# ================= 8. BITGET =================
def get_bitget(symbol):
    try:
        url = f"https://api.bitget.com/api/v2/spot/market/tickers?symbol={symbol}USDT"
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        d = r.json()["data"][0]
        return {
            "exchange": "Bitget",
            "bid": float(d["bidPr"]),
            "ask": float(d["askPr"]),
            "bid_qty": float(d["bidSz"]),
            "ask_qty": float(d["askSz"]),
        }
    except Exception as e:
        return None

# ================= MAIN FETCHER =================
ALL_EXCHANGES = [get_binance, get_coindcx, get_mexc, get_kucoin, get_bybit, get_okx, get_gate, get_bitget]

def fetch_one_coin(coin):
    results = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = [ex.submit(fn, coin) for fn in ALL_EXCHANGES]
        for f in futures:
            res = f.result()
            if res:
                results.append(res)
    return coin, results

def fetch_all():
    print(f"\n--- Fetching at {time.strftime('%H:%M:%S')} ---")
    for coin in COINS:
        coin_name, prices = fetch_one_coin(coin)
        print(f"\n{coin_name}:")
        for p in prices:
            print(f"  {p['exchange']:10} | Bid (Sell): {p['bid']} | Ask (Buy): {p['ask']} | AskQty: {p['ask_qty']}")

        # Simple arbitrage check
        if len(prices) >= 2:
            cheapest = min(prices, key=lambda x: x["ask"])
            costliest = max(prices, key=lambda x: x["bid"])
            diff = (costliest["bid"] - cheapest["ask"]) / cheapest["ask"] * 100
            print(f"  >> BEST: Buy {cheapest['exchange']} @ {cheapest['ask']} -> Sell {costliest['exchange']} @ {costliest['bid']} = {diff:.2f}%")

if __name__ == "__main__":
    while True:
        fetch_all()
        time.sleep(10)  # scan every 10 sec
