import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import mongomock
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.api.app import create_app
from backend.notifications.mobile_push import PushWorker
from backend.services.monitoring import Monitor
from backend.services.alerts import dispatch_commands, save_event

KEY = "test-first-caregiver-access-key-00001"
SECOND = "test-second-caregiver-access-key-0002"
OTHER = "test-other-device-access-key-0000003"
USERS = {
    KEY: {"id": "one", "name": "Người 1", "devices": ["esp32-01"]},
    SECOND: {"id": "two", "name": "Người 2", "devices": ["esp32-01"]},
    OTHER: {"id": "other", "name": "Khác", "devices": ["other"]},
}


class MobileFixture:
    def setUp(self):
        self.db = mongomock.MongoClient(tz_aware=True).signal_lab
        self.store = SimpleNamespace(db=self.db)
        self.client = TestClient(create_app(self.store, USERS))
        self.headers = {"Authorization": "Bearer " + KEY}
        self.now = datetime.now(timezone.utc)
        self.alert = {
            "_id": "esp32-01:event-1",
            "device_id": "esp32-01",
            "event_id": "event-1",
            "kind": "fall",
            "state": "active",
            "revision": 1,
            "received_at": self.now,
        }
        self.db.alert_states.insert_one(self.alert.copy())

    def api(self, method, path, body=None, key=KEY):
        return self.client.request(
            method, "/v1" + path, json=body, headers={"Authorization": "Bearer " + key}
        )


class MobileApiTests(MobileFixture, unittest.TestCase):
    def test_silence_returns_without_device_ack_and_does_not_close_support(self):
        path = "/devices/esp32-01/alerts/event-1/silence"
        result = self.api("POST", path)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["silence_status"], "queued")
        self.assertEqual(result.json()["alarm_state"], "active")
        self.assertEqual(result.json()["care_status"], "open")
        command = self.db.alert_commands.find_one()
        self.assertEqual(
            (command["device_id"], command["event_id"], command["action"]),
            ("esp32-01", "event-1", "clear_alarm"),
        )
        self.assertEqual(command["requested_by"], "one")
        self.assertEqual(self.api("POST", path).status_code, 200)
        self.assertEqual(self.db.alert_commands.count_documents({}), 1)
        mqtt = Mock()
        mqtt.publish.return_value.rc = 0
        dispatch_commands(self.db, mqtt)
        self.assertEqual(mqtt.publish.call_args.args[0], "iot/esp32-01/command")
        self.assertEqual(
            self.api("GET", "/devices/esp32-01/overview").json()["alerts"][0][
                "alarm_state"
            ],
            "active",
        )

    def test_silence_enforces_auth_device_scope_and_active_event(self):
        path = "/devices/esp32-01/alerts/event-1/silence"
        self.assertEqual(self.client.post("/v1" + path).status_code, 401)
        self.assertEqual(self.api("POST", path, key=OTHER).status_code, 403)
        self.assertEqual(
            self.api("POST", "/devices/esp32-01/alerts/missing/silence").status_code,
            404,
        )
        self.db.alert_states.update_one(
            {"_id": self.alert["_id"]}, {"$set": {"state": "cleared"}}
        )
        self.assertEqual(self.api("POST", path).status_code, 409)
        self.assertEqual(self.db.alert_commands.count_documents({}), 0)

    def test_silence_expiry_allows_retry_without_claiming_alarm_cleared(self):
        path = "/devices/esp32-01/alerts/event-1/silence"
        self.api("POST", path)
        self.db.alert_commands.update_one({}, {"$set": {"expires_at": 0}})
        row = self.api("GET", "/devices/esp32-01/overview").json()["alerts"][0]
        self.assertEqual(row["silence_status"], "unconfirmed")
        self.assertEqual(row["alarm_state"], "active")
        self.assertEqual(self.api("POST", path).status_code, 200)
        self.assertEqual(self.db.alert_commands.count_documents({}), 2)

    def test_device_clearance_is_independent_of_support_completion(self):
        self.api("POST", "/devices/esp32-01/alerts/event-1/silence")
        command = self.db.alert_commands.find_one()
        save_event(
            self.db,
            {
                "schema_version": 1,
                "device_id": "esp32-01",
                "event_id": "event-1",
                "revision": 2,
                "kind": "fall",
                "state": "cleared",
                "uptime_ms": 1000,
                "occurred_at": 0,
                "command_id": command["_id"],
                "detector": "pendant_sequence_trial_v1",
            },
        )
        row = self.api("GET", "/devices/esp32-01/overview").json()["alerts"][0]
        self.assertEqual(row["alarm_state"], "cleared")
        self.assertEqual(row["silence_status"], "confirmed")
        self.assertEqual(row["care_status"], "open")

    def test_authentication_required_and_device_allowlist(self):
        self.assertEqual(self.client.get("/v1/profile").status_code, 401)
        self.assertEqual(self.api("GET", "/profile", key="bad").status_code, 401)
        self.assertEqual(
            self.api("GET", "/devices/esp32-01/overview", key=OTHER).status_code, 403
        )
        self.assertEqual(self.api("GET", "/profile").json()["name"], "Người 1")

    def test_no_fabricated_measurement_steps_or_online_state(self):
        data = self.api("GET", "/devices/esp32-01/overview").json()
        self.assertIsNone(data["latest"])
        self.assertEqual(data["steps"]["status"], "unsupported")
        self.assertIsNone(data["steps"]["total"])
        self.assertEqual(data["device_status"], "unknown")

    def test_overview_uses_real_daily_step_snapshots(self):
        from backend.services.steps import save_steps

        day = int((self.now.timestamp() + 25200) // 86400)
        save_steps(
            self.db,
            {
                "device_id": "esp32-01",
                "counter_epoch": "0123456789abcdef",
                "algorithm": "magnitude_rhythm_trial_v1",
                "sensor_ok": True,
                "unassigned": 2,
                "days": [{"day": day, "total": 120}],
            },
            self.now,
        )
        data = self.api("GET", "/devices/esp32-01/overview").json()
        self.assertEqual(data["steps"]["status"], "ready")
        self.assertEqual(data["steps"]["total"], 120)
        self.assertEqual(data["steps"]["distance_m"], 78)
        self.assertEqual(
            data["steps"]["history"], [None, None, None, None, None, None, 120]
        )
        self.assertEqual(data["device_status"], "unknown")
        self.assertEqual(
            self.api("GET", "/devices/other/overview", key=OTHER).json()["steps"][
                "status"
            ],
            "unsupported",
        )

    def test_accept_is_idempotent_and_another_caregiver_cannot_take_over(self):
        path = "/devices/esp32-01/alerts/event-1/accept"
        self.assertEqual(self.api("POST", path).status_code, 200)
        first = self.db.mobile_care_cases.find_one()
        self.assertEqual(self.api("POST", path).status_code, 200)
        self.assertEqual(
            self.db.mobile_care_cases.find_one()["accepted_at"], first["accepted_at"]
        )
        self.assertEqual(self.api("POST", path, key=SECOND).status_code, 409)

    def test_only_acceptor_can_close_and_closing_never_silences_alarm(self):
        base = "/devices/esp32-01/alerts/event-1"
        self.assertEqual(
            self.api("POST", base + "/close", {"outcome": "assisted"}).status_code, 409
        )
        self.api("POST", base + "/accept")
        self.assertEqual(
            self.api(
                "POST", base + "/close", {"outcome": "assisted"}, SECOND
            ).status_code,
            409,
        )
        self.assertEqual(
            self.api("POST", base + "/close", {"outcome": "invalid"}).status_code, 422
        )
        result = self.api("POST", base + "/close", {"outcome": "assisted"})
        self.assertEqual(result.json()["care_status"], "closed")
        self.assertEqual(result.json()["alarm_state"], "active")
        self.assertEqual(self.db.alert_commands.count_documents({}), 0)
        self.assertEqual(
            self.api("POST", base + "/close", {"outcome": "assisted"}).status_code, 200
        )
        self.assertEqual(self.api("POST", base + "/accept").status_code, 409)

    def test_cleared_from_device_does_not_mark_support_finished(self):
        self.db.alert_states.update_one(
            {"_id": self.alert["_id"]}, {"$set": {"state": "cleared", "revision": 2}}
        )
        data = self.api("GET", "/devices/esp32-01/overview").json()["alerts"][0]
        self.assertEqual(data["alarm_state"], "cleared")
        self.assertEqual(data["care_status"], "open")

    def test_schedule_crud_validation_and_device_isolation(self):
        url = "/devices/esp32-01/schedules"
        body = {
            "hour": "08:00",
            "weekdays": [0, 2, 4],
            "grace_minutes": 30,
            "enabled": True,
        }
        row = self.api("POST", url, body).json()
        self.assertEqual(self.api("GET", url).json()[0]["hour"], "08:00")
        self.assertEqual(
            self.api(
                "PUT", url + "/" + row["id"], {**body, "hour": "25:00"}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.api(
                "PUT", url + "/" + row["id"], {**body, "weekdays": [7]}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.api(
                "PUT", url + "/" + row["id"], {**body, "enabled": False}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.api(
                "DELETE", "/devices/other/schedules/" + row["id"], key=OTHER
            ).status_code,
            404,
        )
        self.assertEqual(self.api("DELETE", url + "/" + row["id"]).status_code, 200)
        self.assertEqual(self.db.schedules.count_documents({}), 0)

    def test_notifications_are_scoped(self):
        self.db.notifications.insert_one(
            {"_id": "secret", "device_id": "other", "read": False}
        )
        self.assertEqual(
            self.api("POST", "/devices/esp32-01/notifications/secret/read").status_code,
            404,
        )
        self.assertFalse(self.db.notifications.find_one()["read"])

    def test_missing_raw_returns_not_found_not_demo(self):
        self.assertEqual(
            self.api("GET", "/devices/esp32-01/sessions/gone").status_code, 404
        )

    def test_real_analysis_keeps_quality_gates_and_explicit_session_identity(self):
        import demo

        packets = demo.packets()
        for row in packets:
            row["meta"]["device_id"] = "esp32-01"
        self.db.raw_inbox.insert_one(packets[0])
        partial = self.api("GET", "/devices/esp32-01/sessions/demo-15s").json()
        self.assertFalse(partial["complete"])
        self.assertIsNone(partial["bpm"])
        self.assertIsNone(partial["spo2"])
        history = self.api(
            "GET", "/devices/esp32-01/sessions?include_results=true"
        ).json()
        self.assertIsNone(history[0]["bpm"])
        self.assertFalse(history[0]["complete"])
        self.db.raw_inbox.insert_many(packets[1:])
        complete = self.api("GET", "/devices/esp32-01/sessions/demo-15s").json()
        self.assertTrue(complete["complete"])
        self.assertEqual(complete["samples"], 1500)
        self.assertEqual(complete["calibration_status"], "unvalidated")
        self.assertNotIn("quality", complete)
        self.assertNotIn("window_start_s", complete)
        self.assertNotIn("window_end_s", complete)
        self.assertNotIn("bpm_window", complete)
        self.assertNotIn("spo2_window", complete)
        self.assertIsNotNone(complete["bpm"])
        history = self.api(
            "GET", "/devices/esp32-01/sessions?include_results=true"
        ).json()
        for field in ("bpm", "spo2", "object_temp", "analysis_version", "reasons"):
            self.assertEqual(history[0][field], complete[field])
        self.assertNotIn("bpm", self.api("GET", "/devices/esp32-01/sessions").json()[0])
        self.assertEqual(
            self.api(
                "GET", "/devices/esp32-01/sessions?include_results=true", key=OTHER
            ).status_code,
            403,
        )
        self.assertEqual(
            self.api(
                "GET", "/devices/other/sessions?include_results=true", key=OTHER
            ).json(),
            [],
        )
        self.assertEqual(
            self.api("GET", "/devices/esp32-01/overview").json()["latest"][
                "session_id"
            ],
            "demo-15s",
        )

    def test_history_and_detail_cache_refreshes_when_more_packets_arrive(self):
        import demo
        from backend.api import measurements

        packets = demo.packets()
        for row in packets:
            row["meta"]["device_id"] = "esp32-01"
        self.db.raw_inbox.insert_one(packets[0])
        path = "/devices/esp32-01/sessions"
        with patch.object(
            measurements, "analyze", wraps=measurements.analyze
        ) as analyze:
            partial = self.api("GET", path + "?include_results=true").json()[0]
            detail = self.api("GET", path + "/demo-15s").json()
            self.assertEqual(partial["bpm"], detail["bpm"])
            self.assertEqual(analyze.call_count, 1)
            self.db.raw_inbox.insert_many(packets[1:])
            complete = self.api("GET", path + "?include_results=true").json()[0]
            self.assertTrue(complete["complete"])
            self.assertIsNotNone(complete["bpm"])
            self.assertEqual(analyze.call_count, 2)

    def test_oversized_session_does_not_hide_valid_history(self):
        import demo

        packets = demo.packets()
        for row in packets:
            row["meta"]["device_id"] = "esp32-01"
        self.db.raw_inbox.insert_many(packets)
        self.db.raw_inbox.insert_many(
            [
                {
                    "meta": {"device_id": "esp32-01"},
                    "session_id": "oversized",
                    "ts": self.now,
                }
                for _ in range(201)
            ]
        )
        path = "/devices/esp32-01/sessions"
        response = self.api("GET", path + "?include_results=true")
        self.assertEqual(response.status_code, 200)
        rows = {row["session_id"]: row for row in response.json()}
        self.assertIsNotNone(rows["demo-15s"]["bpm"])
        self.assertIsNone(rows["oversized"]["bpm"])
        self.assertTrue(rows["oversized"]["reasons"])
        self.assertEqual(self.api("GET", path + "/oversized").status_code, 422)

    def test_push_token_owner_and_validation(self):
        body = {"token": "ExpoPushToken[test-token]"}
        self.assertEqual(
            self.api("POST", "/push-token", {"token": "wrong"}).status_code, 422
        )
        self.assertEqual(self.api("POST", "/push-token", body).status_code, 200)
        self.api("DELETE", "/push-token", body, SECOND)
        self.assertEqual(self.db.mobile_push_tokens.count_documents({}), 1)
        self.api("DELETE", "/push-token", body)
        self.assertEqual(self.db.mobile_push_tokens.count_documents({}), 0)

    def test_monitor_due_and_missed_are_visible_without_opening_web(self):
        monitor = Monitor(self.store)
        monitor.save_schedule(
            "esp32-01",
            self.now.astimezone(timezone(timedelta(hours=7))).strftime("%H:%M"),
            [self.now.astimezone(timezone(timedelta(hours=7))).weekday()],
            1,
        )
        self.db.schedules.update_many(
            {}, {"$set": {"active_from": self.now - timedelta(minutes=1)}}
        )
        monitor.schedule_tick(self.now)
        data = self.api("GET", "/devices/esp32-01/overview").json()
        self.assertEqual(data["notifications"][0]["kind"], "measurement_due")
        monitor.schedule_tick(self.now + timedelta(minutes=2))
        self.assertEqual(
            self.db.notifications.count_documents({"kind": "measurement_missed"}), 1
        )

    def test_placeholder_keys_rejected(self):
        with self.assertRaises(RuntimeError):
            create_app(
                self.store,
                {"REPLACE_WITH_A_RANDOM_KEY_AT_LEAST_32_CHARACTERS": USERS[KEY]},
            )


class PushWorkerTests(MobileFixture, unittest.TestCase):
    # Run tests entirely with fake HTTP and in-memory database; never send a notification.
    def setUp(self):
        super().setUp()
        self.db.mobile_push_tokens.insert_one(
            {
                "_id": "ExpoPushToken[test]",
                "actor_id": "one",
                "devices": ["esp32-01"],
                "enabled": True,
                "updated_at": self.now - timedelta(seconds=1),
            }
        )
        self.http = Mock()
        self.worker = PushWorker(self.db, USERS, self.http)

    def test_push_dedup_and_provider_receipt_not_user_acceptance(self):
        self.worker.enqueue(self.now)
        self.worker.enqueue(self.now)
        self.assertEqual(self.db.mobile_push_jobs.count_documents({}), 1)
        self.http.post.return_value.json.return_value = {
            "data": {"status": "ok", "id": "ticket"}
        }
        self.worker.dispatch(self.now)
        self.assertEqual(self.http.post.call_count, 1)
        self.worker.dispatch(self.now)
        self.assertEqual(self.http.post.call_count, 1)
        self.http.post.return_value.json.return_value = {
            "data": {"ticket": {"status": "ok"}}
        }
        self.worker.receipts(self.now + timedelta(seconds=31))
        self.assertEqual(
            self.db.mobile_push_jobs.find_one()["status"], "provider_confirmed"
        )
        self.assertEqual(self.db.mobile_care_cases.count_documents({}), 0)

    def test_revoked_grants_cancel_queued_push(self):
        self.worker.enqueue(self.now)
        self.worker.accounts = {}
        self.worker.dispatch(self.now)
        self.assertEqual(self.http.post.call_count, 0)
        self.assertEqual(self.db.mobile_push_jobs.find_one()["status"], "cancelled")

    def test_retry_survives_worker_restart_and_stops_at_expiry(self):
        self.worker.enqueue(self.now)
        self.http.post.side_effect = ValueError("fake")
        self.worker.dispatch(self.now)
        self.assertEqual(self.db.mobile_push_jobs.find_one()["status"], "retry")
        worker = PushWorker(self.db, USERS, self.http)
        worker.dispatch(self.now + timedelta(minutes=16))
        self.assertEqual(self.db.mobile_push_jobs.find_one()["status"], "expired")

    def test_closed_support_suppresses_pending_alarm_push(self):
        self.worker.enqueue(self.now)
        self.db.mobile_care_cases.insert_one(
            {"_id": self.alert["_id"], "status": "closed"}
        )
        self.worker.dispatch(self.now)
        self.assertEqual(self.http.post.call_count, 0)


if __name__ == "__main__":
    unittest.main()
