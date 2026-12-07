import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

import mongomock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.steps import validate_steps, save_steps, overview_steps
from backend.ingestion.collector import configure_callbacks

ROOT = Path(__file__).resolve().parents[2]


class StepTests(unittest.TestCase):
    def setUp(self):
        self.db = mongomock.MongoClient(tz_aware=True).db
        self.now = datetime(2026, 12, 6, 5, tzinfo=timezone.utc)
        self.day = int((self.now.timestamp() + 25200) // 86400)
        self.packet = {
            "schema_version": 1,
            "device_id": "esp32-01",
            "counter_epoch": "0123456789abcdef",
            "algorithm": "magnitude_rhythm_trial_v1",
            "sensor_ok": True,
            "unassigned": 3,
            "days": [{"day": self.day, "total": 100}],
        }

    def test_validation(self):
        self.assertEqual(
            validate_steps(json.dumps(self.packet), "iot/esp32-01/steps"), self.packet
        )
        for key, value in [
            ("schema_version", True),
            ("sensor_ok", 1),
            ("unassigned", -1),
            ("counter_epoch", "bad"),
            ("days", [{"day": self.day, "total": True}]),
        ]:
            d = copy.deepcopy(self.packet)
            d[key] = value
            with self.assertRaises(ValueError):
                validate_steps(json.dumps(d), "iot/esp32-01/steps")
        with self.assertRaises(ValueError):
            validate_steps(json.dumps(self.packet), "iot/other/steps")

    def test_replay_reordering_restart_and_epoch_reset(self):
        save_steps(self.db, self.packet, self.now)
        save_steps(self.db, self.packet, self.now)
        self.packet["days"][0]["total"] = 120
        save_steps(self.db, self.packet, self.now)
        self.packet["days"][0]["total"] = 90
        save_steps(self.db, self.packet, self.now)
        self.assertEqual(overview_steps(self.db, "esp32-01", self.now)["total"], 120)
        self.packet["counter_epoch"] = "fedcba9876543210"
        self.packet["days"][0]["total"] = 10
        save_steps(self.db, self.packet, self.now)
        self.assertEqual(overview_steps(self.db, "esp32-01", self.now)["total"], 130)

    def test_day_boundary_missing_days_unknown_clock_and_staleness(self):
        self.packet["days"].append({"day": self.day - 1, "total": 50})
        save_steps(self.db, self.packet, self.now)
        o = overview_steps(self.db, "esp32-01", self.now)
        self.assertEqual(o["history"], [None, None, None, None, None, 50, 100])
        self.assertEqual(o["unassigned"], 3)
        midnight = datetime(2026, 12, 6, 17, tzinfo=timezone.utc)
        o = overview_steps(self.db, "esp32-01", midnight)
        self.assertEqual(o["date"], "2026-12-07")
        self.assertIsNone(o["total"])
        self.assertTrue(o["stale"])
        self.assertEqual(
            overview_steps(self.db, "other", self.now)["status"], "unsupported"
        )
        self.packet["days"] = [{"day": self.day + 1, "total": 0}]
        with self.assertRaises(ValueError):
            save_steps(self.db, self.packet, self.now)

    def test_collector_subscribes_and_persists_snapshots(self):
        client = Mock()
        store = Mock(db=self.db)
        configure_callbacks(client, store, Mock())
        client.on_connect(client, None, None, Mock(is_failure=False), None)
        self.assertIn(
            unittest.mock.call("iot/+/steps", qos=1), client.subscribe.call_args_list
        )
        # Use today's date for collector's real-clock validation.
        self.packet["days"][0]["day"] = int(
            (datetime.now(timezone.utc).timestamp() + 25200) // 86400
        )
        msg = Mock(
            topic="iot/esp32-01/steps",
            payload=json.dumps(self.packet).encode(),
            qos=1,
            mid=7,
        )
        client.on_message(client, None, msg)
        self.assertEqual(self.db.step_days.count_documents({}), 1)
        client.ack.assert_called_once_with(7, 1)
        store.save_raw.assert_not_called()

    @unittest.skipUnless(shutil.which("c++"), "C++ compiler required")
    def test_native_detector(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = str(Path(tmp) / "steps")
            subprocess.run(
                [
                    "c++",
                    "-std=c++17",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-I",
                    str(ROOT / "firmware/HealthRawDirect"),
                    str(ROOT / "iot_lab/tests/cpp/step_detector_test.cpp"),
                    "-o",
                    binary,
                ],
                check=True,
                capture_output=True,
            )
            subprocess.run([binary], check=True, capture_output=True)
