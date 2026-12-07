"""Optional Zalo channel; explicit device permissions for each private recipient.

Discovery only reads bot updates. Sending requires explicit CLI/configuration.
Never log HTTP URLs: the provider places the secret token in the URL.
"""

import argparse
import hashlib
import logging
import os
import re
import time
import threading
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import httpx
from pymongo import MongoClient, ReturnDocument

from backend import config  # Loads the existing .env without changing it.
from backend.notifications.zalo_features import Recipients, enqueue_daily

UTC = timezone.utc
TITLES = {
    "measurement_due": "Đến giờ đo",
    "measurement_missed": "Bỏ lịch đo",
    "threshold": "Chỉ số ngoài ngưỡng",
    "sos": "Yêu cầu SOS",
    "fall": "Phát hiện nghi ngã",
}
NOTICE_KINDS = ("measurement_due", "measurement_missed", "threshold")
LOCAL = timezone(timedelta(hours=7))


def notification_text(row):
    """Plain-text messages; describe evidence, then give one relevant next step."""
    kind = row["kind"]
    templates = {
        "measurement_due": (
            "Nhắc lịch đo",
            "Đã đến giờ đo theo lịch bạn đã đặt.\nVui lòng thực hiện một phiên đo theo lịch.",
        ),
        "measurement_missed": (
            "Chưa hoàn thành lịch đo",
            "Chưa ghi nhận phiên đo trong khoảng chờ của lịch hẹn.\nVui lòng thực hiện phiên đo hoặc kiểm tra lại thiết bị.",
        ),
        "threshold": (
            "Chỉ số ngoài ngưỡng",
            "Một chỉ số hợp lệ của phiên đo nằm ngoài ngưỡng đã cài đặt.\nMở Signal Lab để xem chỉ số và ngưỡng tương ứng.\n\nThông báo này không thay thế việc đánh giá sức khỏe.",
        ),
        "sos": (
            "SOS — Cần hỗ trợ",
            "Thiết bị đã gửi yêu cầu hỗ trợ SOS.\nVui lòng liên hệ ngay với người đeo để kiểm tra và hỗ trợ.\n\nMở Signal Lab để xem sự cố và tiếp nhận hỗ trợ.",
        ),
        "fall": (
            "Cảnh báo nghi ngã",
            "Thiết bị ghi nhận dấu hiệu nghi ngã; chưa xác nhận người đeo bị ngã.\nVui lòng liên hệ ngay với người đeo để kiểm tra tình trạng.\n\nMở Signal Lab để xem sự cố và tiếp nhận hỗ trợ.",
        ),
    }
    title, body = templates[kind]
    received = row["received_at"] if kind in ("sos", "fall") else row["created_at"]
    if received.tzinfo is None:
        received = received.replace(tzinfo=UTC)
    stamp = received.astimezone(LOCAL).strftime("%d/%m/%Y %H:%M")
    return f'SIGNAL LAB | {title.upper()}\n\nThiết bị: {row["device_id"]}\nGhi nhận: {stamp} (UTC+7)\n\n{body}'


class ZaloError(Exception):
    def __init__(self, outcome, code=0):
        self.outcome, self.code = outcome, code
        super().__init__(f"zalo_{outcome}_{code}")


class ZaloClient:
    def __init__(self, token, http):
        if not token or any(c.isspace() for c in token) or not token.isascii():
            raise ValueError("Cần cấu hình ZALO_BOT_TOKEN hợp lệ trong iot_lab/.env.")
        self._base = (
            "https://bot-api.zaloplatforms.com/bot" + quote(token, safe=":") + "/"
        )
        self.http = http

    def call(self, method, body=None):
        if method not in ("getMe", "getUpdates", "sendMessage"):
            raise ValueError("unsupported_method")
        try:
            response = self.http.post(self._base + method, json=body or {})
        except httpx.ConnectError:
            raise ZaloError("connect_failed") from None
        except httpx.HTTPError:
            raise ZaloError("unknown") from None
        try:
            data = response.json()
        except (ValueError, TypeError):
            raise ZaloError("unknown") from None
        if not isinstance(data, dict):
            raise ZaloError("unknown")
        if data.get("ok") is False:
            code = data.get("error_code", 0)
            if method == "getUpdates" and code == 408:
                return None  # Official API: no event during the polling window.
            raise ZaloError("rejected", code if isinstance(code, int) else 0)
        if response.status_code != 200 or data.get("ok") is not True:
            raise ZaloError("unknown")
        return data.get("result")

    def send(self, chat, text):
        result = self.call("sendMessage", {"chat_id": chat, "text": text})
        if not isinstance(result, dict) or not result.get("message_id"):
            raise ZaloError("unknown")
        return str(result["message_id"])


def private_chats(result):
    """Only list human private conversations; never auto-authorize a sender."""
    rows = result if isinstance(result, list) else [result]
    chats = {}
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("event_name") != "message.text.received"
        ):
            continue
        message = row.get("message") or {}
        if not isinstance(message, dict):
            continue
        chat, sender = message.get("chat") or {}, message.get("from") or {}
        if not isinstance(chat, dict) or not isinstance(sender, dict):
            continue
        if chat.get("chat_type") != "PRIVATE" or sender.get("is_bot") is not False:
            continue
        key = chat.get("id")
        if isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", key):
            chats[key] = str(sender.get("display_name", "Người dùng"))[:80]
    return chats


def destination():
    chat = os.getenv("ZALO_CHAT_ID", "").strip()
    devices = {v.strip() for v in os.getenv("ZALO_DEVICES", "").split(",") if v.strip()}
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", chat) or not devices:
        raise ValueError(
            "Cấu hình ZALO_CHAT_ID và ZALO_DEVICES trước; không tự chọn người nhận."
        )
    if any(not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", d) for d in devices):
        raise ValueError("ZALO_DEVICES không hợp lệ.")
    return chat, devices


class ZaloWorker:
    def __init__(
        self,
        db,
        client,
        chat,
        devices,
        start_at,
        permission_check=None,
        daily_hour=None,
    ):
        self.db, self.client, self.chat = db, client, chat
        self.devices, self.start_at = set(devices), start_at
        self.permission_check, self.daily_hour = permission_check, daily_hour

    def enqueue(self, now):
        if self.daily_hour:
            enqueue_daily(self.db, self.chat, self.devices, now, self.daily_hour)
        since = max(self.start_at, now - timedelta(minutes=15))
        sources = []
        for row in self.db.alert_states.find(
            {
                "device_id": {"$in": list(self.devices)},
                "state": "active",
                "received_at": {"$gte": since},
            }
        ):
            if row.get("kind") not in ("fall", "sos"):
                continue
            sources.append(
                (
                    "alarm",
                    row,
                    row["received_at"],
                    row["received_at"] + timedelta(minutes=15),
                )
            )
        for row in self.db.notifications.find(
            {
                "device_id": {"$in": list(self.devices)},
                "kind": {"$in": list(NOTICE_KINDS)},
                "created_at": {"$gte": since},
            }
        ):
            sources.append(
                (
                    "notice",
                    row,
                    row["created_at"],
                    row.get("expires_at") or row["created_at"] + timedelta(minutes=15),
                )
            )
        for kind, row, created, expires in sources:
            job = {
                "chat_id": self.chat,
                "device_id": row["device_id"],
                "source_kind": kind,
                "source_id": row["_id"],
                "expires_at": expires,
            }
            if expires <= now or not self.current(job):
                continue
            key = hashlib.sha256(
                f'{self.chat}|{kind}|{row["device_id"]}|{row["_id"]}'.encode()
            ).hexdigest()
            text = notification_text(row)
            self.db.zalo_jobs.update_one(
                {"_id": key},
                {
                    "$setOnInsert": {
                        **job,
                        "text": text,
                        "status": "pending",
                        "attempts": 0,
                        "next_at": now,
                        "created_at": now,
                        "cleanup_at": now + timedelta(days=30),
                    }
                },
                upsert=True,
            )

    def current(self, job):
        if job["chat_id"] != self.chat or job["device_id"] not in self.devices:
            return False
        if self.permission_check and job["device_id"] not in self.permission_check(
            self.chat
        ):
            return False
        if job["source_kind"] == "daily_steps":
            return bool(self.daily_hour)
        if job["source_kind"] == "alarm":
            row = self.db.alert_states.find_one(
                {
                    "_id": job["source_id"],
                    "device_id": job["device_id"],
                    "state": "active",
                }
            )
            care = self.db.mobile_care_cases.find_one({"_id": job["source_id"]}) or {}
            return bool(row) and care.get("status") != "closed"
        row = self.db.notifications.find_one(
            {"_id": job["source_id"], "device_id": job["device_id"]}
        )
        return (
            bool(row)
            and not row.get("read")
            and row.get("mqtt_status") not in ("cancelled", "expired")
        )

    def dispatch(self, now):
        base, started = now, time.monotonic()
        jobs = self.db.zalo_jobs
        jobs.update_many(
            {"chat_id": self.chat, "status": "sending", "next_at": {"$lte": now}},
            {
                "$set": {
                    "status": "unknown",
                    "last_error": "interrupted_send_no_auto_replay",
                }
            },
        )
        jobs.update_many(
            {
                "chat_id": self.chat,
                "status": {"$in": ["pending", "retry"]},
                "expires_at": {"$lte": now},
            },
            {"$set": {"status": "expired"}},
        )
        for _ in range(16):
            now = base + timedelta(seconds=time.monotonic() - started)
            job = jobs.find_one_and_update(
                {
                    "chat_id": self.chat,
                    "status": {"$in": ["pending", "retry"]},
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
            if not self.current(job):
                jobs.update_one({"_id": job["_id"]}, {"$set": {"status": "cancelled"}})
                continue
            try:
                message_id = self.client.send(self.chat, job["text"])
                update = {
                    "status": "provider_accepted",
                    "message_id": message_id,
                    "sent_at": now,
                }
            except ZaloError as exc:
                retry = exc.outcome == "connect_failed" and job["attempts"] < 5
                update = {
                    "status": (
                        "retry"
                        if retry
                        else "unknown" if exc.outcome == "unknown" else "failed"
                    ),
                    "last_error": str(exc),
                    "next_at": now
                    + timedelta(seconds=min(300, 15 * 2 ** job["attempts"])),
                }
            jobs.update_one({"_id": job["_id"], "status": "sending"}, {"$set": update})


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--discover",
        action="store_true",
        help="Kiểm tra bot và đọc người vừa nhắn; không gửi tin.",
    )
    group.add_argument(
        "--send-test",
        action="store_true",
        help="Chủ động gửi một tin thử tới ZALO_CHAT_ID đã chọn.",
    )
    group.add_argument(
        "--create-invite",
        metavar="DEVICES",
        help="Tạo mã mời 10 phút cho danh sách thiết bị, ngăn cách dấu phẩy.",
    )
    args = parser.parse_args()
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.CRITICAL)
    with httpx.Client(timeout=35, follow_redirects=False) as http:
        client = ZaloClient(os.getenv("ZALO_BOT_TOKEN", "").strip(), http)
        if args.discover:
            bot = client.call("getMe") or {}
            print(
                "Kết nối bot hợp lệ:",
                bot.get("account_name", "(không có tên)"),
                flush=True,
            )
            print("Đang chờ tối đa 30 giây; hãy nhắn một tin mới cho bot.", flush=True)
            chats = private_chats(client.call("getUpdates", {"timeout": "30"}))
            if not chats:
                print(
                    "Chưa thấy tin riêng mới. Nhắn lại cho bot rồi chạy lại. Nếu đang dùng webhook, không tự xóa webhook."
                )
            for chat, name in chats.items():
                print(f"Người gửi: {name}\nZALO_CHAT_ID={chat}")
            print(
                "Chỉ chọn chat của bạn trong .env; thêm ZALO_DEVICES là danh sách thiết bị được phép."
            )
            return
        chat, devices = destination()
        if args.send_test:
            client.send(
                chat,
                "Signal Lab: tin THỬ NGHIỆM kết nối Zalo, không phải cảnh báo thực tế.",
            )
            print(
                "Zalo API đã chấp nhận tin thử. Hãy kiểm tra Zalo; chưa xác nhận người nhận đã đọc."
            )
            return
        if (
            not args.create_invite
            and os.getenv("ZALO_ENABLED", "false").lower() != "true"
        ):
            raise ValueError("ZALO_ENABLED=false; chưa bật gửi tự động.")
        mongo = MongoClient(config.MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=8000)
        mongo.admin.command("ping")
        db = mongo[config.MONGO_DB]
        registry = Recipients(db, devices)
        registry.setup(chat, datetime.now(UTC))
        if args.create_invite:
            code = registry.invite(
                {d.strip() for d in args.create_invite.split(",") if d.strip()},
                datetime.now(UTC),
            )
            print(
                "Mã dùng một lần, hiệu lực 10 phút. Chỉ gửi riêng cho người được phép nhận cảnh báo:"
            )
            print("DANGKY " + code)
            return
        db.zalo_jobs.create_index([("status", 1), ("next_at", 1)])
        db.zalo_jobs.create_index("cleanup_at", expireAfterSeconds=0)
        stop = threading.Event()
        if os.getenv("ZALO_REGISTRATION_ENABLED", "false").lower() == "true":

            def listen():
                with httpx.Client(timeout=25, follow_redirects=False) as reader:
                    receiver = ZaloClient(
                        os.getenv("ZALO_BOT_TOKEN", "").strip(), reader
                    )
                    while not stop.is_set():
                        try:
                            result = receiver.call("getUpdates", {"timeout": "20"})
                            registry.ingest(result, datetime.now(UTC))
                            registry.process(receiver, datetime.now(UTC))
                        except Exception:
                            print(
                                "Kênh đăng ký chưa hoàn tất lượt xử lý; kiểm tra mạng hoặc webhook. Không in token."
                            )
                            stop.wait(5)

            threading.Thread(
                target=listen, daemon=True, name="zalo-registration"
            ).start()
        started, workers = datetime.now(UTC), {}
        daily_hour = (
            os.getenv("ZALO_DAILY_TIME", "23:00")
            if os.getenv("ZALO_DAILY_ENABLED", "false").lower() == "true"
            else None
        )
        if daily_hour and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", daily_hour):
            raise ValueError("ZALO_DAILY_TIME phải là HH:mm hợp lệ.")
        print(
            "Worker Zalo đang chạy; chỉ theo dõi sự kiện mới từ lúc khởi động. Ctrl+C để dừng."
        )
        try:
            while True:
                try:
                    members = list(db.zalo_subscribers.find({"enabled": True}))
                except Exception:
                    print(
                        "Chưa đọc được người nhận; sẽ thử lại, không in thông tin kết nối."
                    )
                    stop.wait(5)
                    continue
                for member in members:
                    try:
                        allowed = registry.allowed(member["_id"])
                        if not allowed:
                            continue
                        worker = workers.get(member["_id"])
                        if worker is None:
                            worker = workers[member["_id"]] = ZaloWorker(
                                db,
                                client,
                                member["_id"],
                                allowed,
                                max(started, member["registered_at"]),
                                registry.allowed,
                                daily_hour,
                            )
                        worker.devices = allowed
                        now = datetime.now(UTC)
                        worker.enqueue(now)
                        worker.dispatch(now)
                    except Exception:
                        print(
                            "Một người nhận chưa hoàn tất lượt xử lý; không in thông tin riêng tư."
                        )
                try:
                    db.zalo_state.update_one(
                        {"_id": "worker"},
                        {"$set": {"heartbeat": datetime.now(UTC)}},
                        upsert=True,
                    )
                except Exception:
                    print("Chưa cập nhật được heartbeat Zalo; sẽ thử lại.")
                stop.wait(5)
        finally:
            stop.set()
            mongo.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except ZaloError as error:
        raise SystemExit(
            f"Không hoàn tất yêu cầu: {error}. Không in token hoặc phản hồi riêng tư."
        ) from None
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit(
            "Không hoàn tất kết nối/cấu hình; kiểm tra môi trường và MongoDB. Không in chi tiết nhạy cảm."
        ) from None
