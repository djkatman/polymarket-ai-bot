"""
手動テスト用スクリプト。
直接実行することでサンプル注文を送信できる。
"""
import requests
import json
import os
import time
from dotenv import load_dotenv
from auth import sign_request
from order_signer import sign_order

load_dotenv()

API = "https://clob.polymarket.com"

API_KEY = os.getenv("POLY_API_KEY")
API_SECRET = os.getenv("POLY_SECRET")
PASSPHRASE = os.getenv("POLY_PASSPHRASE")
PRIVATE_KEY = os.getenv("POLY_PRIVATE_KEY")
ADDRESS = os.getenv("POLY_ADDRESS")


def send_order(token_id: str, price_int: int, size: int, side: int):
    order = {
        "maker": ADDRESS,
        "tokenId": token_id,
        "price": price_int,
        "size": size,
        "side": side,
        "expiration": 0,
        "nonce": int(time.time()),
    }

    signature = sign_order(PRIVATE_KEY, order)
    payload = {"order": order, "signature": signature}
    body = json.dumps(payload)
    path = "/orders"

    sig, ts = sign_request(API_SECRET, "POST", path, body)

    headers = {
        "POLY_ADDRESS": ADDRESS,
        "POLY_SIGNATURE": sig,
        "POLY_TIMESTAMP": ts,
        "POLY_API_KEY": API_KEY,
        "POLY_PASSPHRASE": PASSPHRASE,
        "Content-Type": "application/json",
    }

    r = requests.post(API + path, headers=headers, data=body, timeout=10)
    return r.json()


if __name__ == "__main__":
    result = send_order(token_id="123456", price_int=62, size=10, side=0)
    print(result)