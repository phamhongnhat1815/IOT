"""Optional durable Expo Push worker. Run separately, never in Streamlit or MQTT callbacks."""

import hashlib
import json
import logging
import os
import time
from datetime import datetime, timedelta, timezone

import httpx
from pymongo import ReturnDocument

from backend import config
from backend.data.storage import MongoStore

UTC = timezone.utc
log = logging.getLogger("mobile-push")
EXPO = "https://exp.host/--/api/v2/push"


class PushWorker:
    def __init__(self, db, accounts, client):
        self.db, self.accounts, self.client = db, accounts, client

    def authorized(self, token):
        user = next(
            (a for a in self.accounts.values() if a["id"] == token["actor_id"]), None
        )
        return set(token["devices"]) & set(user["devices"]) if user else set()

    def enqueue(self, now):
        for token in self.db.mobile_push_tokens.find({"enabled": True}):
            devices = self.authorized(token)
            if not devices:
                continue
            since = max(token["updated_at"], now - timedelta(minutes=15))
            sources = []
            for row in self.db.alert_states.find(
                {
                    "device_id": {"$in": list(devices)},
                    "received_at": {"$gte": since},
                    "state": "active",
                }
            ):
                care = self.db.mobile_care_cases.find_one({"_id": row["_id"]}) or {}
                if care.get("status") == "closed":
                    continue
                title = "Yêu cầu SOS" if row["kind"] == "sos" else "Phát hiện nghi ngã"
                sources.append(
                    (
                        "alarm",
                        row["_id"],
                        row["device_id"],
                        title,
                        "Có sự cố cần kiểm tra. Mở ứng dụng để tiếp nhận hỗ trợ.",
                        row["received_at"] + timedelta(minutes=15),
                    )
                )
            for row in self.db.notifications.find(
                {"device_id": {"$in": list(devices)}, "created_at": {"$gte": since}}
            ):
                if row.get("mqtt_status") in ("cancelled", "expired") or row.get(
                    "read"
                ):
                    continue
                expires = row.get("expires_at") or row["created_at"] + timedelta(
                    minutes=15
                )
                if expires <= now:
                    continue
                title = {
                    "measurement_due": "Đến giờ đo",
                    "measurement_missed": "Bỏ lịch đo",
                    "threshold": "Chỉ số ngoài ngưỡng",
                }.get(row["kind"], "Thông báo Signal Lab")
                # Do not expose health measurements in lock-screen notification content.
                sources.append(
                    (
                        "notice",
                        row["_id"],
                        row["device_id"],
                        title,
                        "Bạn có thông báo mới. Mở ứng dụng để xem chi tiết.",
                        expires,
                    )
                )
            for kind, source, device, title, body, expires in sources:
                key = hashlib.sha256(
                    f'{token["_id"]}|{kind}|{source}'.encode()
                ).hexdigest()
                self.db.mobile_push_jobs.update_one(
                    {"_id": key},
                    {
                        "$setOnInsert": {
                            "token": token["_id"],
                            "actor_id": token["actor_id"],
                            "source_kind": kind,
                            "source_id": source,
                            "device_id": device,
                            "title": title,
                            "body": body,
                            "status": "pending",
                            "attempts": 0,
                            "next_at": now,
                            "created_at": now,
                            "expires_at": expires,
                        }
                    },
                    upsert=True,
                )

    def source_current(self, job):
        if job["source_kind"] == "alarm":
            row = self.db.alert_states.find_one(
                {"_id": job["source_id"], "state": "active"}
            )
            care = self.db.mobile_care_cases.find_one({"_id": job["source_id"]}) or {}
            return bool(row) and care.get("status") != "closed"
        row = self.db.notifications.find_one({"_id": job["source_id"]})
        return (
            bool(row)
            and not row.get("read")
            and row.get("mqtt_status") not in ("cancelled", "expired")
        )

    def dispatch(self, now):
        base = now
        started = time.monotonic()
        self.db.mobile_push_jobs.update_many(
            {
                "status": {"$in": ["pending", "retry", "sending"]},
                "expires_at": {"$lte": now},
            },
            {"$set": {"status": "expired"}},
        )
        for _ in range(32):
            now = base + timedelta(seconds=time.monotonic() - started)
            job = self.db.mobile_push_jobs.find_one_and_update(
                {
                    "status": {"$in": ["pending", "retry", "sending"]},
                    "next_at": {"$lte": now},
                    "expires_at": {"$gt": now},
                },
                {
                    "$set": {
                        "status": "sending",
                        "next_at": now + timedelta(seconds=60),
                    },
                    "$inc": {"attempts": 1},
                },
                return_document=ReturnDocument.AFTER,
            )
            if not job:
                break
            token = self.db.mobile_push_tokens.find_one(
                {"_id": job["token"], "actor_id": job["actor_id"], "enabled": True}
            )
            if (
                not token
                or job["device_id"] not in self.authorized(token)
                or not self.source_current(job)
            ):
                self.db.mobile_push_jobs.update_one(
                    {"_id": job["_id"]}, {"$set": {"status": "cancelled"}}
                )
                continue
            try:
                response = self.client.post(
                    EXPO + "/send",
                    json={
                        "to": job["token"],
                        "title": job["title"],
                        "body": job["body"],
                        "sound": "default",
                        "channelId": "care-alerts",
                        "priority": "high",
                        "ttl": max(1, int((job["expires_at"] - now).total_seconds())),
                        "data": {
                            "device_id": job["device_id"],
                            "source_id": job["source_id"],
                        },
                    },
                )
                response.raise_for_status()
                ticket = response.json()["data"]
                if isinstance(ticket, list):
                    ticket = ticket[0]
                if ticket.get("status") != "ok" or not ticket.get("id"):
                    if ticket.get("details", {}).get("error") == "DeviceNotRegistered":
                        self.db.mobile_push_tokens.update_one(
                            {"_id": job["token"]}, {"$set": {"enabled": False}}
                        )
                        self.db.mobile_push_jobs.update_one(
                            {"_id": job["_id"]}, {"$set": {"status": "invalid_token"}}
                        )
                        continue
                    raise ValueError("provider_rejected")
                self.db.mobile_push_jobs.update_one(
                    {"_id": job["_id"]},
                    {
                        "$set": {
                            "status": "provider_accepted",
                            "ticket_id": ticket["id"],
                            "ticket_at": now,
                            "receipt_at": now + timedelta(seconds=30),
                        }
                    },
                )
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
                self.db.mobile_push_jobs.update_one(
                    {"_id": job["_id"]},
                    {
                        "$set": {
                            "status": "failed" if job["attempts"] >= 5 else "retry",
                            "last_error": "send_failed_or_unconfirmed",
                            "next_at": now
                            + timedelta(seconds=min(300, 15 * 2 ** job["attempts"])),
                        }
                    },
                )

    def receipts(self, now):
        rows = list(
            self.db.mobile_push_jobs.find(
                {"status": "provider_accepted", "receipt_at": {"$lte": now}}
            ).limit(100)
        )
        if not rows:
            return
        response = self.client.post(
            EXPO + "/getReceipts", json={"ids": [r["ticket_id"] for r in rows]}
        )
        response.raise_for_status()
        receipts = response.json()["data"]
        for row in rows:
            receipt = receipts.get(row["ticket_id"])
            if receipt:
                state = (
                    "provider_confirmed"
                    if receipt.get("status") == "ok"
                    else "provider_failed"
                )
                self.db.mobile_push_jobs.update_one(
                    {"_id": row["_id"]}, {"$set": {"status": state, "checked_at": now}}
                )
                if receipt.get("details", {}).get("error") == "DeviceNotRegistered":
                    self.db.mobile_push_tokens.update_one(
                        {"_id": row["token"]}, {"$set": {"enabled": False}}
                    )
            elif now - row["ticket_at"] > timedelta(hours=24):
                self.db.mobile_push_jobs.update_one(
                    {"_id": row["_id"]}, {"$set": {"status": "receipt_unknown"}}
                )
            else:
                self.db.mobile_push_jobs.update_one(
                    {"_id": row["_id"]},
                    {"$set": {"receipt_at": now + timedelta(minutes=1)}},
                )


def main():
    if os.getenv("MOBILE_PUSH_ENABLED", "false").lower() != "true":
        raise SystemExit("MOBILE_PUSH_ENABLED is false; no notifications sent.")
    from backend.api.app import create_app

    create_app()  # Validate access-key configuration before doing any work.
    accounts = json.loads(os.getenv("MOBILE_USERS", "{}"))
    if not accounts:
        raise SystemExit("Configure MOBILE_USERS first.")
    store = MongoStore()
    headers = (
        {"Authorization": "Bearer " + os.environ["EXPO_ACCESS_TOKEN"]}
        if os.getenv("EXPO_ACCESS_TOKEN")
        else {}
    )
    with httpx.Client(timeout=10, headers=headers) as client:
        worker = PushWorker(store.db, accounts, client)
        while True:
            try:
                now = datetime.now(UTC)
                worker.enqueue(now)
                worker.dispatch(now)
                worker.receipts(now)
                store.db.mobile_push_state.update_one(
                    {"_id": "worker"}, {"$set": {"heartbeat": now}}, upsert=True
                )
            except Exception as exc:
                # Exception text or response bodies can contain credentials or private data.
                log.warning("Mobile push worker retry (%s)", type(exc).__name__)
            time.sleep(5)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
