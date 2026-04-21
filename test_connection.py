"""
Quick diagnostic script - tests correct Binance signing method.
"""
import os, hmac, hashlib, time, requests
from urllib.parse import urlencode, quote
from dotenv import load_dotenv

load_dotenv()

API_KEY    = os.getenv("BINANCE_API_KEY", "").strip()
API_SECRET = os.getenv("BINANCE_API_SECRET", "").strip()

print("=== Credential Check ===")
print(f"API Key    : {API_KEY[:6]}...{API_KEY[-4:]}  (len={len(API_KEY)})")
print(f"API Secret : {API_SECRET[:4]}...{API_SECRET[-4:]}  (len={len(API_SECRET)})")

def sign(params, secret):
    qs = urlencode(params)
    sig = hmac.new(secret.encode("utf-8"), qs.encode("utf-8"), hashlib.sha256).hexdigest()
    return qs + "&signature=" + sig

print("\n=== Test 1: POST body only ===")
params = {"symbol":"BTCUSDT","side":"BUY","type":"MARKET","quantity":"0.001","timestamp":int(time.time()*1000)}
signed_qs = sign(params, API_SECRET)
r = requests.post(
    "https://testnet.binance.vision/api/v3/order",
    data=signed_qs,
    headers={"X-MBX-APIKEY": API_KEY, "Content-Type": "application/x-www-form-urlencoded"},
    timeout=10,
)
print(f"Status: {r.status_code}  Response: {r.text[:120]}")

print("\n=== Test 2: URL query string only ===")
params = {"symbol":"BTCUSDT","side":"BUY","type":"MARKET","quantity":"0.001","timestamp":int(time.time()*1000)}
signed_qs = sign(params, API_SECRET)
r = requests.post(
    f"https://testnet.binance.vision/api/v3/order?{signed_qs}",
    headers={"X-MBX-APIKEY": API_KEY},
    timeout=10,
)
print(f"Status: {r.status_code}  Response: {r.text[:120]}")

print("\n=== Test 3: Mixed - params in body, signature in URL ===")
params = {"symbol":"BTCUSDT","side":"BUY","type":"MARKET","quantity":"0.001","timestamp":int(time.time()*1000)}
signed_qs = sign(params, API_SECRET)
r = requests.post(
    f"https://testnet.binance.vision/api/v3/order?signature={signed_qs.split('signature=')[1]}",
    data=urlencode(params),
    headers={"X-MBX-APIKEY": API_KEY, "Content-Type": "application/x-www-form-urlencoded"},
    timeout=10,
)
print(f"Status: {r.status_code}  Response: {r.text[:120]}")