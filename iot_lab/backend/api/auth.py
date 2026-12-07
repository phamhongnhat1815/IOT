"""Caregiver access keys and per-device authorization."""

import hmac
import json
import os
import re
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

DEVICE = re.compile(r"[A-Za-z0-9_-]{1,31}\Z")


def access_dependency(accounts=None):
    # Each access key belongs to one caregiver and an explicit list of devices.
    # No default credentials, public registration, or database credentials in the app.
    if accounts is None:
        try:
            accounts = json.loads(os.getenv("MOBILE_USERS", "{}"))
        except json.JSONDecodeError:
            raise RuntimeError("MOBILE_USERS must be valid JSON") from None
    if not isinstance(accounts, dict) or any(
        not isinstance(k, str)
        or len(k) < 32
        or k.startswith("REPLACE_")
        or not isinstance(v, dict)
        or not isinstance(v.get("id"), str)
        or not v["id"]
        or not isinstance(v.get("name"), str)
        or not v["name"].strip()
        or not isinstance(v.get("devices"), list)
        or not v["devices"]
        or any(not isinstance(d, str) or not DEVICE.fullmatch(d) for d in v["devices"])
        for k, v in accounts.items()
    ):
        raise RuntimeError(
            "MOBILE_USERS requires keys >=32 characters, id, name and device allowlists"
        )
    if len({v["id"] for v in accounts.values()}) != len(accounts):
        raise RuntimeError("Caregiver IDs must be unique")
    auth = HTTPBearer(auto_error=False)

    def actor(credentials: HTTPAuthorizationCredentials | None = Depends(auth)):
        if credentials and credentials.scheme.lower() == "bearer":
            for key, value in accounts.items():
                if hmac.compare_digest(credentials.credentials.encode(), key.encode()):
                    return value
        raise HTTPException(401, "Mã truy cập không hợp lệ hoặc chưa được cấu hình.")

    return actor


def allowed(device, user):
    if device not in user["devices"]:
        raise HTTPException(403, "Bạn chưa được liên kết với thiết bị này.")
