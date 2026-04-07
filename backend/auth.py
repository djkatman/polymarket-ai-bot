import hmac
import hashlib
import base64
import time

def sign_request(secret, method, path, body=""):

    timestamp = str(int(time.time()))

    message = timestamp + method + path + body

    signature = hmac.new(
        base64.b64decode(secret),
        message.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    signature = base64.b64encode(signature).decode()

    return signature, timestamp