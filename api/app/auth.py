import hashlib
import hmac
import json
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException

from . import config


def _check_init_data(init_data: str) -> dict:
    pairs = dict(parse_qsl(init_data, strict_parsing=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "no hash")

    check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", config.BOT_TOKEN.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(401, "bad signature")

    return json.loads(pairs.get("user", "{}"))


def operator(
    authorization: str | None = Header(None),
    x_dev_operator: str | None = Header(None),
) -> int:
    if config.DEV_MODE and x_dev_operator:
        return int(x_dev_operator)

    if not authorization or not authorization.startswith("tma "):
        raise HTTPException(401, "auth required")

    user = _check_init_data(authorization[4:])
    uid = user.get("id")
    if uid not in config.OPERATOR_IDS:
        raise HTTPException(403, "not an operator")
    return uid
