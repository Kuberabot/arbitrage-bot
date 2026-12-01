import os
import requests
from datetime import datetime, timezone, timedelta
from flask import Flask, jsonify, render_template_string

os.environ['TZ'] = 'Asia/Kolkata'
app = Flask(__name__)

IST = timezone(timedelta(hours=5, minutes=30))

def get_ist_now():
    return datetime.now(IST).strftime("%d %b %Y, %I:%M:%S %p IST")

def get_coindcx_price():
    # Indian Price - 【entity-CoinDCX¦canonical_name=CoinDCX】 - This will match your phone
    try:
        r = requests.get("https://api.coindcx.com/exchange/ticker", timeout=10)
        data = r.json()
        for item in data:
            if item['market'] == 'OPINR':
                return float(item['last_price'])
        return None
    except:
        return None

def get_binance_price():
    # 【entity-Binance¦canonical_name=Binance】 India endpoint - api1 is for Asia
    try:
        # 1. OP Price in USDT from 【entity-Binance¦canonical_name=Binance】
        r1 = requests.get("https://api1.binance.com/api/v3/ticker/bookTicker?symbol=OPUSDT", timeout=10)
        op_usdt = float(r1.json()['bidPrice'])
        # 2. USDT Price in INR from 【entity-CoinDCX¦canonical_name=CoinDCX】
        r2 = requests.get("https://api.coindcx.com/exchange/ticker", timeout=10)
        usdt_inr = None
        for item in r2.json():
            if item['market'] == 'USDTINR':
                usdt_inr = float(item['last_price'])
                break
        if usdt_inr:
            return op_usdt * usdt_inr, op_usdt, usdt_inr
        return None, None, None
    except:
        return None, None, None

HTML = """
<html><head><title>OP Arbitrage - India</title>
<meta http-equiv="refresh" content="30">
<style>body{font-family:Arial;background:#0f172a;color:white;text-align:center;padding:20px}
.card{background:#1e293b;padding:20px;border-radius:15px;margin:15px auto;max-width:400px}
.big{font-size:32px;font-weight:bold}.green{color:#22c55e}.red{color:#ef4444}
small{color:#94a3b8}</style></head>
<body><h2>🇮🇳 OP Arbitrage - India</h2>
<p><small>Location: India (Mumbai Price) | Last Scan: {{ time }}</small></p>
<div class="card"><p>【entity-CoinDCX¦canonical_name=CoinDCX】 (India)</p><div class="big">₹{{ 【entity-coindcx¦canonical_name=CoinDCX】 }}</div></div>
<div class="card"><p>Binance (Converted to INR)</p><div class="big">₹{{ binance_inr }}</div><small>OP/USDT ${{ op_usdt }} x USDT ₹{{ usdt_inr }}</small></div>
<div class="card"><p>Difference</p><div class="big {{ color }}">₹{{ diff }} ({{ pct }}%)</div>
<p>{{ signal }}</p></div>
<p><small>Auto-refresh every 30 sec | Server: Render (USA) but Price: India</small></p>
</body></html>
"""

@app.route('/')
def home():
    coindcx = get_coindcx_price()
    binance_inr, op_usdt, usdt_inr = get_binance_price()

    if not coindcx or not binance_inr:
        return f"<h2 style='text-align:center'>Fetching Indian Price...<br>Last Scan: {get_ist_now()}</h2><meta http-equiv='refresh' content='5'>"

    diff = round(coindcx - binance_inr, 4)
    pct = round((diff / binance_inr) * 100, 3)
    color = "green" if diff > 0 else "red"
    if pct > 0.5:
        signal = "✅ BUY on Binance, SELL on CoinDCX"
    elif pct < -0.5:
        signal = "✅ BUY on CoinDCX, SELL on Binance"
    else:
        signal = "⏳ No profit - Wait"

    return render_template_string(HTML, time=get_ist_now(), coindcx=coindcx,
        binance_inr=round(binance_inr, 4), op_usdt=op_usdt, usdt_inr=usdt_inr,
        diff=diff, pct=pct, color=color, signal=signal)

@app.route('/api')
def api():
    coindcx = get_coindcx_price()
    binance_inr, op_usdt, usdt_inr = get_binance_price()
    return jsonify({
        "time_ist": get_ist_now(),
        "location": "India",
        "coindcx_op_inr": coindcx,
        "binance_op_inr": round(binance_inr, 4) if binance_inr else None,
        "binance_op_usdt": op_usdt,
        "usdt_inr": usdt_inr,
        "difference": round(【entity-coindcx¦canonical_name=CoinDCX】 - binance_inr, 4) if 【entity-coindcx¦canonical_name=CoinDCX】 and binance_inr else None
    })

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
