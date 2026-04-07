from web3 import Web3
import config

POLYGON_RPC = "https://polygon-rpc.com"

w3 = Web3(Web3.HTTPProvider(POLYGON_RPC))

account = w3.eth.account.from_key(config.PRIVATE_KEY)

def get_address():
    return account.address