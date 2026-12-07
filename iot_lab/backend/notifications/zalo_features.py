"""Opt-in recipients and daily step summaries. No sensor data is fabricated here."""

import hashlib
import re
import secrets
import time
import unicodedata
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

UTC = timezone.utc
LOCAL = timezone(timedelta(hours=7))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def utc(value):
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


class Recipients:
    def __init__(self, db, devices):
        self.db, self.devices = db, set(devices)

    def setup(self, owner_chat, now):
        self.db.zalo_invites.create_index("expires_at", expireAfterSeconds=0)
        self.db.zalo_incoming.create_index("cleanup_at", expireAfterSeconds=0)
        self.db.device_daily_steps.create_index(
            [("device_id", 1), ("date", 1)], unique=True
        )
        self.db.zalo_subscribers.update_one(
            {"_id": owner_chat},
            {
                "$setOnInsert": {
                    "devices": sorted(self.devices),
                    "enabled": True,
                    "registered_at": now,
                    "admin_seed": True,
                }
            },
            upsert=True,
        )

    def allowed(self, chat):
        row = self.db.zalo_subscribers.find_one({"_id": chat, "enabled": True})
        return set(row.get("devices", [])) & self.devices if row else set()

    def apply_member(self, job, now, devices=None):
        """An older retry must not override a later opt-out or re-registration."""
        query = {
            "_id": job["chat_id"],
            "$or": [
                {"last_action_ms": {"$exists": False}},
                {"last_action_ms": {"$lt": job["message_date"]}},
                {"last_action_ms": job["message_date"], "last_action_key": job["_id"]},
            ],
        }
        update = {
            "$set": {
                "enabled": devices is not None,
                "last_action_ms": job["message_date"],
                "last_action_key": job["_id"],
            }
        }
        if devices is not None:
            update["$addToSet"] = {"devices": {"$each": sorted(devices)}}
            update["$setOnInsert"] = {"registered_at": now}
        else:
            update["$set"]["disabled_at"] = now
        try:
            result = self.db.zalo_subscribers.update_one(
                query, update, upsert=devices is not None
            )
            return bool(result.matched_count or result.upserted_id)
        except DuplicateKeyError:
            return False

    def invite(self, devices, now):
        devices = set(devices)
        if not devices or not devices <= self.devices:
            raise ValueError("Chỉ tạo mã mời cho thiết bị nằm trong ZALO_DEVICES.")
        code = secrets.token_hex(6).upper()
        self.db.zalo_invites.insert_one(
            {
                "_id": digest(code),
                "devices": sorted(devices),
                "expires_at": now + timedelta(minutes=10),
            }
        )
        return code

    def ingest(self, result, now):
        rows = result if isinstance(result, list) else [result]
        for row in rows:
            if (
                not isinstance(row, dict)
                or row.get("event_name") != "message.text.received"
            ):
                continue
            message = row.get("message")
            if not isinstance(message, dict):
                continue
            chat, sender = message.get("chat"), message.get("from")
            if not isinstance(chat, dict) or not isinstance(sender, dict):
                continue
            chat_id, msg_id = chat.get("id"), message.get("message_id")
            if (
                chat.get("chat_type") != "PRIVATE"
                or sender.get("is_bot") is not False
                or sender.get("id") != chat_id
                or not isinstance(chat_id, str)
                or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", chat_id)
                or not isinstance(msg_id, str)
                or not 1 <= len(msg_id) <= 200
            ):
                continue
            stamp = message.get("date")
            if type(stamp) is not int or abs(now.timestamp() - stamp / 1000) > 600:
                continue
            text = message.get("text", "")
            if not isinstance(text, str):
                continue
            normalized = (
                "".join(
                    c
                    for c in unicodedata.normalize("NFD", text[:200])
                    if not unicodedata.combining(c)
                )
                .replace("đ", "d")
                .replace("Đ", "D")
                .upper()
                .strip()
                .lstrip("/")
            )
            match = re.fullmatch(r"(?:DANGKY|DANG KY)\s+([A-F0-9]{12})", normalized)
            command = (
                "register"
                if match
                else (
                    "stop"
                    if normalized in ("HUY", "HUY DANG KY", "STOP")
                    else (
                        "status"
                        if normalized in ("TRANGTHAI", "TRANG THAI")
                        else "help"
                    )
                )
            )
            key = digest(chat_id + "|" + msg_id)
            if self.db.zalo_incoming.find_one({"_id": key}):
                continue
            if (
                self.db.zalo_incoming.count_documents(
                    {
                        "chat_id": chat_id,
                        "created_at": {"$gte": now - timedelta(minutes=1)},
                    }
                )
                >= 10
            ):
                continue
            # Persist only command + code hash, never raw message text or plaintext invite.
            self.db.zalo_incoming.update_one(
                {"_id": key},
                {
                    "$setOnInsert": {
                        "chat_id": chat_id,
                        "command": command,
                        "invite_hash": digest(match[1]) if match else None,
                        "message_date": stamp,
                        "status": "pending",
                        "created_at": now,
                        "cleanup_at": now + timedelta(days=30),
                    }
                },
                upsert=True,
            )

    def process(self, client, now):
        base, started = now, time.monotonic()
        inbox = self.db.zalo_incoming
        for _ in range(20):
            now = base + timedelta(seconds=time.monotonic() - started)
            job = inbox.find_one_and_update(
                {
                    "status": "pending",
                    "created_at": {"$gte": now - timedelta(minutes=10)},
                },
                {
                    "$set": {
                        "status": "processing",
                        "lease_until": now + timedelta(seconds=60),
                    }
                },
                return_document=ReturnDocument.AFTER,
            )
            if not job:
                break
            chat = job["chat_id"]
            try:
                if job["command"] == "register":
                    invite = self.db.zalo_invites.find_one_and_update(
                        {
                            "_id": job["invite_hash"],
                            "expires_at": {"$gt": now},
                            "$or": [
                                {"claimed_by": {"$exists": False}},
                                {"claimed_by": chat, "claim_message": job["_id"]},
                            ],
                        },
                        {"$set": {"claimed_by": chat, "claim_message": job["_id"]}},
                        return_document=ReturnDocument.AFTER,
                    )
                    allowed = set(invite["devices"]) & self.devices if invite else set()
                    if allowed and self.apply_member(job, now, allowed):
                        reply = (
                            "SIGNAL LAB | ĐĂNG KÝ THÀNH CÔNG\nThiết bị: "
                            + ", ".join(sorted(self.allowed(chat)))
                            + "\nBạn sẽ nhận cảnh báo và báo cáo bước chân nếu được bật. Nhắn HUY để dừng nhận."
                        )
                    else:
                        reply = "SIGNAL LAB | CHƯA ĐĂNG KÝ\nMã mời không hợp lệ, đã được sử dụng hoặc hết hạn. Vui lòng xin mã mới từ người quản lý thiết bị."
                elif job["command"] == "stop":
                    self.apply_member(job, now)
                    if not self.allowed(chat):
                        self.db.zalo_jobs.update_many(
                            {"chat_id": chat, "status": {"$in": ["pending", "retry"]}},
                            {"$set": {"status": "cancelled"}},
                        )
                        reply = "SIGNAL LAB | ĐÃ HỦY NHẬN THÔNG BÁO\nBạn sẽ không nhận cảnh báo và báo cáo tiếp theo. Để đăng ký lại, hãy xin mã mời mới."
                    else:
                        reply = "SIGNAL LAB | YÊU CẦU CŨ\nTrạng thái mới hơn được giữ nguyên. Nhắn TRANGTHAI để kiểm tra."
                elif job["command"] == "status":
                    allowed = self.allowed(chat)
                    reply = "SIGNAL LAB | TRẠNG THÁI\n" + (
                        "Đang nhận cho: " + ", ".join(sorted(allowed))
                        if allowed
                        else "Chưa đăng ký hoặc đã hủy nhận thông báo."
                    )
                else:
                    reply = "SIGNAL LAB | HƯỚNG DẪN\nNhắn DANGKY <mã mời> để đăng ký. Mã do người quản lý thiết bị cấp, có hiệu lực 10 phút.\nNhắn HUY để dừng nhận; TRANGTHAI để kiểm tra. Nhắn hello không tự cấp quyền nhận cảnh báo."
                # Mark applied before network reply; an uncertain reply is never replayed automatically.
                inbox.update_one({"_id": job["_id"]}, {"$set": {"status": "applied"}})
            except Exception:
                inbox.update_one({"_id": job["_id"]}, {"$set": {"status": "pending"}})
                break
            try:
                client.send(chat, reply)
                status = "reply_accepted"
            except Exception:
                status = "reply_unknown"
            inbox.update_one({"_id": job["_id"]}, {"$set": {"status": status}})
        inbox.update_many(
            {"status": "processing", "lease_until": {"$lte": now}},
            {"$set": {"status": "pending"}},
        )


def daily_text(db, device, day, now):
    row = db.device_daily_steps.find_one({"device_id": device, "date": day})
    updated = row.get("updated_at") if row else None
    valid = (
        bool(row)
        and row.get("source") == "device"
        and type(row.get("total")) is int
        and 0 <= row["total"] <= 1000000
        and isinstance(updated, datetime)
        and utc(updated) <= now
        and utc(updated).astimezone(LOCAL).date().isoformat() == day
    )
    date = datetime.strptime(day, "%Y-%m-%d").strftime("%d/%m/%Y")
    header = f"SIGNAL LAB | BÁO CÁO BƯỚC CHÂN\n\nThiết bị: {device}\nNgày: {date}\n"
    if not valid:
        return (
            header
            + "\nChưa có dữ liệu bước chân thật từ thiết bị trong ngày. Chức năng đang chờ tích hợp dữ liệu thiết bị; hệ thống không dùng số bước minh họa."
        )
    total = f'{row["total"]:,}'.replace(",", ".")
    at = utc(updated).astimezone(LOCAL).strftime("%H:%M")
    return (
        header
        + f"\nSố bước ghi nhận: {total} bước\nDữ liệu cập nhật lúc: {at} (UTC+7)\n\nĐây là số bước theo dữ liệu thiết bị đã gửi, không phải toàn bộ hoạt động nếu thiết bị ngừng cập nhật."
    )


def enqueue_daily(db, chat, devices, now, hour):
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", hour):
        raise ValueError("ZALO_DAILY_TIME phải là HH:mm hợp lệ.")
    local = now.astimezone(LOCAL)
    h, m = map(int, hour.split(":"))
    due = local.replace(hour=h, minute=m, second=0, microsecond=0)
    expires = min(
        due + timedelta(hours=1), (due + timedelta(days=1)).replace(hour=0, minute=0)
    )
    if not due <= local < expires:
        return
    day = local.date().isoformat()
    for device in devices:
        key = digest(f"{chat}|daily_steps|{device}|{day}")
        db.zalo_jobs.update_one(
            {"_id": key},
            {
                "$setOnInsert": {
                    "chat_id": chat,
                    "device_id": device,
                    "source_kind": "daily_steps",
                    "source_id": day,
                    "text": daily_text(db, device, day, now),
                    "status": "pending",
                    "attempts": 0,
                    "next_at": now,
                    "created_at": now,
                    "expires_at": expires.astimezone(UTC),
                    "cleanup_at": now + timedelta(days=30),
                }
            },
            upsert=True,
        )
