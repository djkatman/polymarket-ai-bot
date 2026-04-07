from eth_account import Account
from eth_account.messages import encode_structured_data
import time

CHAIN_ID = 137

def sign_order(private_key, order):

    domain = {
        "name": "ClobOrder",
        "version": "1",
        "chainId": CHAIN_ID
    }

    types = {
        "Order": [
            {"name": "maker", "type": "address"},
            {"name": "tokenId", "type": "uint256"},
            {"name": "price", "type": "uint256"},
            {"name": "size", "type": "uint256"},
            {"name": "side", "type": "uint8"},
            {"name": "expiration", "type": "uint256"},
            {"name": "nonce", "type": "uint256"},
        ]
    }

    structured = {
        "domain": domain,
        "types": types,
        "primaryType": "Order",
        "message": order
    }

    acct = Account.from_key(private_key)

    message = encode_structured_data(structured)

    sig = acct.sign_message(message)

    return sig.signature.hex()