import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import httpx
import mongomock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.notifications.zalo_notifications import (
    ZaloClient,
    ZaloError,
    ZaloWorker,
    destination,
    private_chats,
    notification_text,
)


class ZaloTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.db = mongomock.MongoClient(tz_aware=True).lab
        self.api = Mock()
        self.api.send.return_value = "message-test"
        self.worker = ZaloWorker(
            self.db, self.api, "my-chat", {"esp32-01"}, self.now - timedelta(seconds=1)
        )
        self.db.notifications.insert_one(
            {
                "_id": "n1",
                "device_id": "esp32-01",
                "kind": "measurement_due",
                "created_at": self.now,
                "read": False,
                "mqtt_status": "pending",
            }
        )

    def test_messages_give_event_specific_actions_without_false_fall_confirmation(self):
        time_utc = datetime(2026, 12, 4, 18, 51, tzinfo=timezone.utc)
        row = {"device_id": "esp32-01", "created_at": time_utc, "received_at": time_utc}
        messages = {
            kind: notification_text({**row, "kind": kind})
            for kind in (
                "measurement_due",
                "measurement_missed",
                "threshold",
                "sos",
                "fall",
            )
        }
        for text in messages.values():
            self.assertIn("Ghi nhận: 05/12/2026 01:51 (UTC+7)", text)
            self.assertLessEqual(len(text), 2000)
            self.assertNotIn("Máy chủ nhận", text)
        self.assertIn("thực hiện một phiên đo", messages["measurement_due"])
        self.assertNotIn("đánh giá sức khỏe", messages["measurement_due"])
        self.assertIn("trong khoảng chờ", messages["measurement_missed"])
        self.assertIn("chỉ số hợp lệ", messages["threshold"])
        self.assertIn("liên hệ ngay với người đeo", messages["sos"])
        self.assertIn("chưa xác nhận người đeo bị ngã", messages["fall"])
        self.assertNotIn("đã bị ngã", messages["fall"])

    def test_queued_alarm_uses_its_receive_time_not_measurement_or_send_time(self):
        stamp = self.now - timedelta(seconds=30)
        self.db.alert_states.insert_one(
            {
                "_id": "sos1",
                "device_id": "esp32-01",
                "kind": "sos",
                "state": "active",
                "received_at": stamp,
            }
        )
        self.worker.start_at = stamp
        self.worker.enqueue(self.now)
        queued = self.db.zalo_jobs.find_one({"source_id": "sos1"})
        self.assertEqual(
            queued["text"],
            notification_text(
                {"device_id": "esp32-01", "kind": "sos", "received_at": stamp}
            ),
        )

    def test_discovery_never_accepts_a_group_or_bot(self):
        event = {
            "event_name": "message.text.received",
            "message": {
                "chat": {"id": "my-chat", "chat_type": "PRIVATE"},
                "from": {"is_bot": False, "display_name": "Test"},
            },
        }
        self.assertEqual(private_chats(event), {"my-chat": "Test"})
        event["message"]["chat"]["chat_type"] = "GROUP"
        self.assertEqual(private_chats(event), {})
        event["message"]["chat"]["chat_type"] = "PRIVATE"
        event["message"]["from"]["is_bot"] = True
        self.assertEqual(private_chats(event), {})
        self.assertEqual(private_chats([None, {"message": "bad"}]), {})

    def test_explicit_destination_is_required(self):
        with patch.dict(os.environ, {"ZALO_CHAT_ID": "", "ZALO_DEVICES": "esp32-01"}):
            with self.assertRaises(ValueError):
                destination()
        with patch.dict(
            os.environ, {"ZALO_CHAT_ID": "my-chat", "ZALO_DEVICES": "esp32-01,esp32-02"}
        ):
            self.assertEqual(destination(), ("my-chat", {"esp32-01", "esp32-02"}))

    def test_api_timeout_does_not_expose_token_or_private_response(self):
        http = Mock()
        http.post.side_effect = httpx.ReadTimeout("SECRET_TOKEN and private text")
        client = ZaloClient("123456:SECRET_TOKEN", http)
        with self.assertRaises(ZaloError) as caught:
            client.send("my-chat", "test")
        self.assertEqual(caught.exception.outcome, "unknown")
        self.assertNotIn("SECRET", str(caught.exception))
        http.post.side_effect = None
        http.post.return_value = httpx.Response(
            401, json={"ok": False, "error_code": 401, "description": "SECRET_TOKEN"}
        )
        with self.assertRaises(ZaloError) as caught:
            client.call("getMe")
        self.assertEqual(str(caught.exception), "zalo_rejected_401")

    def test_provider_success_requires_message_id(self):
        http = Mock()
        http.post.return_value = httpx.Response(
            200, json={"ok": True, "result": {"message_id": "m1"}}
        )
        client = ZaloClient("123456:TEST_TOKEN", http)
        self.assertEqual(client.send("my-chat", "test"), "m1")
        self.assertEqual(
            http.post.call_args.kwargs["json"], {"chat_id": "my-chat", "text": "test"}
        )
        http.post.return_value = httpx.Response(200, json={"ok": True, "result": {}})
        with self.assertRaises(ZaloError):
            client.send("my-chat", "test")

    def test_no_update_timeout_is_normal_but_other_methods_do_not_hide_it(self):
        http = Mock()
        http.post.return_value = httpx.Response(
            200, json={"ok": False, "error_code": 408}
        )
        client = ZaloClient("123456:TEST_TOKEN", http)
        self.assertIsNone(client.call("getUpdates", {"timeout": "30"}))
        with self.assertRaises(ZaloError):
            client.send("my-chat", "test")

    def test_jobs_are_deduplicated_and_provider_acceptance_is_not_read_receipt(self):
        self.worker.enqueue(self.now)
        self.worker.enqueue(self.now)
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 1)
        self.worker.dispatch(self.now)
        self.worker.enqueue(self.now)
        self.worker.dispatch(self.now)
        self.assertEqual(self.api.send.call_count, 1)
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "provider_accepted")
        self.assertNotIn("read", self.db.zalo_jobs.find_one())

    def test_read_cancelled_expired_and_other_device_are_not_queued(self):
        original = self.db.notifications.find_one()
        for key, updates in [
            ("other", {"device_id": "other"}),
            ("read", {"read": True}),
            ("cancel", {"mqtt_status": "cancelled"}),
            ("expired", {"expires_at": self.now - timedelta(seconds=1)}),
        ]:
            self.db.notifications.insert_one({**original, "_id": key, **updates})
        self.worker.enqueue(self.now)
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 1)
        self.db.notifications.update_one({"_id": "n1"}, {"$set": {"read": True}})
        self.worker.dispatch(self.now)
        self.api.send.assert_not_called()
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "cancelled")

    def test_closed_care_cancels_an_alarm_without_silencing_it(self):
        self.db.alert_states.insert_one(
            {
                "_id": "alarm",
                "device_id": "esp32-01",
                "kind": "fall",
                "state": "active",
                "received_at": self.now,
            }
        )
        self.worker.enqueue(self.now)
        self.db.mobile_care_cases.insert_one({"_id": "alarm", "status": "closed"})
        self.worker.dispatch(self.now)
        job = self.db.zalo_jobs.find_one({"source_id": "alarm"})
        self.assertEqual(job["status"], "cancelled")
        self.assertEqual(self.db.alert_states.find_one()["state"], "active")

    def test_ambiguous_send_or_crash_is_not_automatically_replayed(self):
        self.worker.enqueue(self.now)
        self.api.send.side_effect = ZaloError("unknown")
        self.worker.dispatch(self.now)
        self.worker.dispatch(self.now + timedelta(minutes=2))
        self.assertEqual(self.api.send.call_count, 1)
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "unknown")
        self.db.zalo_jobs.update_one(
            {}, {"$set": {"status": "sending", "next_at": self.now}}
        )
        self.worker.dispatch(self.now)
        self.assertEqual(self.api.send.call_count, 1)

    def test_connection_failure_retries_and_expiry_stops_sending(self):
        self.worker.enqueue(self.now)
        self.api.send.side_effect = ZaloError("connect_failed")
        self.worker.dispatch(self.now)
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "retry")
        self.api.send.side_effect = None
        self.worker.dispatch(self.now + timedelta(seconds=31))
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "provider_accepted")
        self.db.zalo_jobs.update_one(
            {}, {"$set": {"status": "pending", "next_at": self.now}}
        )
        self.worker.dispatch(self.now + timedelta(minutes=16))
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "expired")
        self.assertEqual(self.api.send.call_count, 2)

    def test_startup_does_not_replay_old_events_and_other_chat_is_not_claimed(self):
        self.worker.start_at = self.now + timedelta(seconds=1)
        self.worker.enqueue(self.now + timedelta(seconds=2))
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 0)
        self.worker.start_at = self.now - timedelta(seconds=1)
        self.worker.enqueue(self.now)
        self.db.zalo_jobs.update_one({}, {"$set": {"chat_id": "someone-else"}})
        self.worker.dispatch(self.now)
        self.api.send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
