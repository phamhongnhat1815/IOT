import json
import sys
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import mongomock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.notifications.zalo_features import (
    Recipients,
    daily_text,
    enqueue_daily,
    digest,
)
from backend.notifications.zalo_notifications import ZaloWorker
from backend.services.steps import save_steps, validate_steps


class ZaloFeatureTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 5, 16, 0, tzinfo=timezone.utc)  # 23:00 UTC+7
        # Keep MongoDB TTL on the scenario clock, independent of the day tests run.
        clock = patch("mongomock.utcnow", return_value=self.now.replace(tzinfo=None))
        clock.start()
        self.addCleanup(clock.stop)
        self.db = mongomock.MongoClient(tz_aware=True).lab
        self.api = Mock()
        self.api.send.return_value = "m1"
        self.registry = Recipients(self.db, {"esp32-01"})
        self.registry.setup("owner", self.now - timedelta(hours=1))
        self.sequence = 0

    def event(self, chat_id, text, mid="msg1", **extra):
        self.sequence += 1
        return {
            "event_name": "message.text.received",
            "message": {
                "message_id": mid,
                "date": int(self.now.timestamp() * 1000) + self.sequence,
                "text": text,
                "from": {"id": chat_id, "is_bot": False},
                "chat": {"id": chat_id, "chat_type": "PRIVATE"},
                **extra,
            },
        }

    def command(self, chat, text, mid="msg1"):
        self.registry.ingest(self.event(chat, text, mid), self.now)
        self.registry.process(self.api, self.now)

    def test_hello_does_not_enroll_or_reveal_devices(self):
        self.command("stranger", "hello")
        self.assertEqual(self.registry.allowed("stranger"), set())
        self.assertNotIn("esp32-01", self.api.send.call_args.args[1])

    def test_one_time_invite_grants_only_selected_devices_and_deduplicates_reply(self):
        code = self.registry.invite({"esp32-01"}, self.now)
        self.assertNotIn(code, str(self.db.zalo_invites.find_one()))
        self.command("friend", "đăng ký " + code)
        self.assertEqual(self.registry.allowed("friend"), {"esp32-01"})
        self.command("friend", "đăng ký " + code)
        self.assertEqual(self.api.send.call_count, 1)
        self.command("someone-else", "DANGKY " + code)
        self.assertEqual(self.registry.allowed("someone-else"), set())

    def test_expired_or_unknown_invites_do_not_grant_access(self):
        code = self.registry.invite({"esp32-01"}, self.now - timedelta(minutes=11))
        self.command("friend", "DANGKY " + code)
        self.assertEqual(self.registry.allowed("friend"), set())
        self.command("friend", "DANGKY AAAAAAAAAAAA", "m2")
        self.assertEqual(self.registry.allowed("friend"), set())
        with self.assertRaises(ValueError):
            self.registry.invite({"other-device"}, self.now)

    def test_stop_persists_after_restart_and_cancels_pending_jobs(self):
        self.db.zalo_jobs.insert_one({"chat_id": "owner", "status": "pending"})
        self.command("owner", "HUY")
        self.registry.setup("owner", self.now)
        self.assertEqual(self.registry.allowed("owner"), set())
        self.assertEqual(self.db.zalo_jobs.find_one()["status"], "cancelled")
        code = self.registry.invite({"esp32-01"}, self.now)
        self.command("owner", "DANGKY " + code, "again")
        self.assertEqual(self.registry.allowed("owner"), {"esp32-01"})
        self.command("owner", "HUY")  # old update replay must not undo new registration
        self.assertEqual(self.registry.allowed("owner"), {"esp32-01"})

    def test_group_spoofed_sender_or_stale_message_cannot_enroll(self):
        code = self.registry.invite({"esp32-01"}, self.now)
        for i, extra in enumerate(
            [
                {"chat": {"id": "friend", "chat_type": "GROUP"}},
                {"from": {"id": "different", "is_bot": False}},
                {"date": int((self.now - timedelta(hours=1)).timestamp() * 1000)},
            ]
        ):
            self.registry.ingest(
                self.event("friend", "DANGKY " + code, str(i), **extra), self.now
            )
        self.registry.process(self.api, self.now)
        self.assertEqual(self.registry.allowed("friend"), set())
        self.api.send.assert_not_called()

    def test_multi_recipient_jobs_and_permissions_are_independent(self):
        self.command("friend", "DANGKY " + self.registry.invite({"esp32-01"}, self.now))
        self.db.notifications.insert_one(
            {
                "_id": "n1",
                "kind": "measurement_due",
                "device_id": "esp32-01",
                "created_at": self.now,
                "read": False,
                "mqtt_status": "pending",
            }
        )
        workers = [
            ZaloWorker(
                self.db, self.api, chat, {"esp32-01"}, self.now, self.registry.allowed
            )
            for chat in ("owner", "friend")
        ]
        for worker in workers:
            worker.enqueue(self.now)
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 2)
        self.command("friend", "HUY", "stop")
        self.api.reset_mock()
        for worker in workers:
            worker.dispatch(self.now)
        self.assertEqual(self.api.send.call_count, 1)
        self.assertEqual(self.api.send.call_args.args[0], "owner")

    def test_daily_is_due_at_23_local_once_per_recipient_day_and_device(self):
        enqueue_daily(
            self.db, "owner", {"esp32-01"}, self.now - timedelta(seconds=1), "23:00"
        )
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 0)
        enqueue_daily(self.db, "owner", {"esp32-01"}, self.now, "23:00")
        enqueue_daily(
            self.db, "owner", {"esp32-01"}, self.now + timedelta(minutes=1), "23:00"
        )
        enqueue_daily(self.db, "friend", {"esp32-01"}, self.now, "23:00")
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 2)
        self.assertEqual(self.db.zalo_jobs.find_one()["source_id"], "2026-12-05")
        enqueue_daily(
            self.db, "owner", {"esp32-01"}, self.now + timedelta(hours=1), "23:00"
        )
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 2)

    def test_missing_or_legacy_or_invalid_steps_never_become_zero(self):
        missing = daily_text(self.db, "esp32-01", "2026-12-05", self.now)
        self.assertIn("Chưa có dữ liệu", missing)
        self.db.device_daily_steps.insert_one(
            {
                "device_id": "esp32-01",
                "date": "2026-12-05",
                "total": 3240,
                "source": "device",
                "updated_at": self.now,
            }
        )
        self.assertIn(
            "Chưa có dữ liệu", daily_text(self.db, "esp32-01", "2026-12-05", self.now)
        )
        for total, updated in [
            (-1, self.now),
            (None, self.now),
            (True, self.now),
            (4.5, self.now),
            (1000001, self.now),
            (3240, None),
            (3240, self.now - timedelta(days=1)),
            (3240, self.now + timedelta(minutes=1)),
        ]:
            self.db.step_days.delete_many({})
            self.db.step_days.insert_one(
                {
                    "device_id": "esp32-01",
                    "day": int((self.now.timestamp() + 25200) // 86400),
                    "total": total,
                    "received_at": updated,
                }
            )
            text = daily_text(self.db, "esp32-01", "2026-12-05", self.now)
            self.assertIn("Chưa có dữ liệu", text)
            self.assertNotIn("Số bước ghi nhận:", text)

    def test_real_zero_and_integer_total_show_latest_update_time(self):
        self.db.step_days.insert_one(
            {
                "device_id": "esp32-01",
                "day": int((self.now.timestamp() + 25200) // 86400),
                "total": 3240,
                "received_at": self.now - timedelta(minutes=10),
            }
        )
        text = daily_text(self.db, "esp32-01", "2026-12-05", self.now)
        self.assertIn("3.240 bước", text)
        self.assertIn("22:50 (UTC+7)", text)
        self.db.step_days.update_one({}, {"$set": {"total": 0}})
        self.assertIn("0 bước", daily_text(self.db, "esp32-01", "2026-12-05", self.now))

    def test_device_snapshots_replay_and_reset_feed_daily_worker(self):
        day = int((self.now.timestamp() + 25200) // 86400)
        packet = {
            "schema_version": 1,
            "device_id": "esp32-01",
            "counter_epoch": "0123456789abcdef",
            "algorithm": "magnitude_rhythm_trial_v1",
            "sensor_ok": True,
            "unassigned": 99,
            "days": [{"day": day, "total": 3000}, {"day": day - 1, "total": 9000}],
        }

        def persist(at):
            save_steps(
                self.db, validate_steps(json.dumps(packet), "iot/esp32-01/steps"), at
            )

        persist(self.now - timedelta(minutes=20))
        persist(self.now - timedelta(minutes=19))
        packet["days"][0]["total"] = 2900
        persist(self.now - timedelta(minutes=18))
        packet["counter_epoch"] = "fedcba9876543210"
        packet["days"] = [{"day": day, "total": 240}]
        persist(self.now - timedelta(minutes=10))
        self.db.step_days.insert_one(
            {
                "device_id": "other-device", "day": day, "total": 88888,
                "received_at": self.now,
            }
        )
        worker = ZaloWorker(
            self.db, self.api, "owner", {"esp32-01"}, self.now,
            self.registry.allowed, "23:00"
        )
        worker.enqueue(self.now)
        worker.enqueue(self.now + timedelta(minutes=1))
        worker.dispatch(self.now)
        self.api.send.assert_called_once()
        text = self.api.send.call_args.args[1]
        self.assertIn("3.240 bước", text)
        self.assertIn("22:50 (UTC+7)", text)
        self.assertNotIn("9.000", text)
        self.assertNotIn("88.888", text)

    def test_daily_uses_vietnam_day_at_midnight_and_accepts_naive_mongo_time(self):
        midnight = self.now.replace(hour=17)  # 00:00 next day UTC+7
        day = int((midnight.timestamp() + 25200) // 86400)
        for offset, total in [(-1, 8000), (0, 12)]:
            self.db.step_days.insert_one(
                {
                    "device_id": "esp32-01", "day": day + offset, "total": total,
                    "received_at": midnight.replace(tzinfo=None),
                }
            )
        text = daily_text(self.db, "esp32-01", "2026-12-06", midnight)
        self.assertIn("12 bước", text)
        self.assertIn("00:00 (UTC+7)", text)
        self.assertNotIn("8.000", text)

    def test_invalid_epoch_row_does_not_silently_produce_partial_total(self):
        day = int((self.now.timestamp() + 25200) // 86400)
        for total in [120, -1]:
            self.db.step_days.insert_one(
                {
                    "device_id": "esp32-01", "day": day, "total": total,
                    "received_at": self.now,
                }
            )
        self.assertIn(
            "Chưa có dữ liệu", daily_text(self.db, "esp32-01", "2026-12-05", self.now)
        )

    def test_daily_jobs_respect_opt_out_before_sending(self):
        worker = ZaloWorker(
            self.db,
            self.api,
            "owner",
            {"esp32-01"},
            self.now,
            self.registry.allowed,
            "23:00",
        )
        worker.enqueue(self.now)
        self.command("owner", "HUY")
        self.api.reset_mock()
        worker.dispatch(self.now)
        self.api.send.assert_not_called()

    def test_daily_invalid_time_rejected_and_earlier_day_never_backfilled(self):
        with self.assertRaises(ValueError):
            enqueue_daily(self.db, "owner", {"esp32-01"}, self.now, "25:00")
        enqueue_daily(
            self.db, "owner", {"esp32-01"}, self.now + timedelta(hours=2), "23:00"
        )
        self.assertEqual(self.db.zalo_jobs.count_documents({}), 0)

    def test_recovering_old_registration_does_not_override_a_newer_stop(self):
        self.command(
            "friend",
            "DANGKY " + self.registry.invite({"esp32-01"}, self.now),
            "register",
        )
        old = self.db.zalo_incoming.find_one({"chat_id": "friend"})
        self.command("friend", "HUY", "stop")
        self.db.zalo_incoming.update_one(
            {"_id": old["_id"]}, {"$set": {"status": "pending"}}
        )
        self.registry.process(self.api, self.now)
        self.assertEqual(self.registry.allowed("friend"), set())


if __name__ == "__main__":
    unittest.main()
