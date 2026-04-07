import time
import requests
from web3 import Web3
from eth_account import Account
from eth_account.messages import encode_structured_data
import os
from dotenv import load_dotenv

load_dotenv()

PRIVATE_KEY = os.getenv("POLY_PRIVATE_KEY")
ADDRESS = os.getenv("POLY_ADDRESS")

CHAIN_ID = 137
API = "https://clob.polymarket.com"

timestamp = str(int(time.time()))
nonce = 0

domain = {
    "name": "ClobAuthDomain",
    "version": "1",
    "chainId": CHAIN_ID
}

types = {
    "ClobAuth": [
        {"name": "address", "type": "address"},
        {"name": "timestamp", "type": "string"},
        {"name": "nonce", "type": "uint256"},
        {"name": "message", "type": "string"},
    ]
}

value = {
    "address": ADDRESS,
    "timestamp": timestamp,
    "nonce": nonce,
    "message": "This message attests that I control the given wallet",
}

structured = {
    "domain": domain,
    "types": types,
    "primaryType": "ClobAuth",
    "message": value
}

acct = Account.from_key(PRIVATE_KEY)
message = encode_structured_data(structured)
signature = acct.sign_message(message).signature.hex()

headers = {
    "POLY_ADDRESS": ADDRESS,
    "POLY_SIGNATURE": signature,
    "POLY_TIMESTAMP": timestamp,
    "POLY_NONCE": str(nonce)
}

r = requests.post(
    f"{API}/auth/api-key",
    headers=headers
)

print(r.json())