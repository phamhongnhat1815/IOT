"""Durable daily step snapshots. Cumulative maxima make QoS/replay idempotent."""

import json
import re
from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError

LOCAL = timezone(timedelta(hours=7))
DEVICE = re.compile(r"[A-Za-z0-9_-]{1,31}\Z")
EPOCH = re.compile(r"[0-9a-f]{16}\Z")
ALGORITHM = "magnitude_rhythm_trial_v1"
TRIAL_STEP_LENGTH_M = 0.65  # Assumption for estimated distance; not a measured stride.


def validate_steps(payload, topic):
    if len(payload) > 2048:
        raise ValueError("step packet too large")
    d = json.loads(payload)
    if not isinstance(d, dict):
        raise ValueError("step packet must be an object")
    device = d.get("device_id")
    if (
        not isinstance(device, str)
        or not DEVICE.fullmatch(device)
        or topic != f"iot/{device}/steps"
    ):
        raise ValueError("step device/topic mismatch")
    if (
        type(d.get("schema_version")) is not int
        or d["schema_version"] != 1
        or d.get("algorithm") != ALGORITHM
    ):
        raise ValueError("unsupported step schema/algorithm")
    if not isinstance(d.get("counter_epoch"), str) or not EPOCH.fullmatch(
        d["counter_epoch"]
    ):
        raise ValueError("invalid counter epoch")
    if (
        type(d.get("sensor_ok")) is not bool
        or type(d.get("unassigned")) is not int
        or not 0 <= d["unassigned"] <= 4294967295
    ):
        raise ValueError("invalid step state")
    days = d.get("days")
    if not isinstance(days, list) or len(days) > 8:
        raise ValueError("invalid step days")
    seen = set()
    for row in days:
        if (
            not isinstance(row, dict)
            or type(row.get("day")) is not int
            or not 19000 <= row["day"] <= 50000
        ):
            raise ValueError("invalid step day")
        if (
            row["day"] in seen
            or type(row.get("total")) is not int
            or not 0 <= row["total"] <= 1000000
        ):
            raise ValueError("invalid/duplicate step count")
        seen.add(row["day"])
    return d


def save_steps(db, d, now=None):
    now = now or datetime.now(timezone.utc)
    # Reject future clock errors rather than presenting tomorrow's counter as today.
    today = int((now.timestamp() + 25200) // 86400)
    if any(row["day"] > today for row in d["days"]):
        raise ValueError("future step day")
    epoch = d["counter_epoch"]
    for row in d["days"]:
        key = f"{d['device_id']}:{epoch}:{row['day']}"
        query = {"_id": key}
        update = {
            "$max": {"total": row["total"]},
            "$set": {"received_at": now},
            "$setOnInsert": {
                "device_id": d["device_id"],
                "counter_epoch": epoch,
                "day": row["day"],
            },
        }
        try:
            db.step_days.update_one(query, update, upsert=True)
        except DuplicateKeyError:
            db.step_days.update_one(query, update)
    query = {"_id": f"{d['device_id']}:{epoch}"}
    update = {
        "$max": {"unassigned": d["unassigned"]},
        "$set": {
            "device_id": d["device_id"],
            "received_at": now,
            "sensor_ok": d["sensor_ok"],
            "algorithm": d["algorithm"],
        },
    }
    try:
        db.step_devices.update_one(query, update, upsert=True)
    except DuplicateKeyError:
        db.step_devices.update_one(query, update)


def overview_steps(db, device, now=None):
    now = now or datetime.now(timezone.utc)
    state = db.step_devices.find_one({"device_id": device}, sort=[("received_at", -1)])
    if state is None:
        return {"status": "unsupported", "total": None, "updated_at": None}
    today = int((now.timestamp() + 25200) // 86400)
    counts = {}
    for row in db.step_days.find(
        {"device_id": device, "day": {"$gte": today - 6, "$lte": today}}
    ):
        counts[row["day"]] = counts.get(row["day"], 0) + row["total"]
    updated = state["received_at"]
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    unassigned = sum(
        r.get("unassigned", 0) for r in db.step_devices.find({"device_id": device})
    )
    return {
        "status": "ready",
        "total": counts.get(today),
        "updated_at": updated,
        "distance_m": (
            round(counts[today] * TRIAL_STEP_LENGTH_M, 2) if today in counts else None
        ),
        "step_length_m": TRIAL_STEP_LENGTH_M,
        "date": now.astimezone(LOCAL).date().isoformat(),
        "history": [counts.get(day) for day in range(today - 6, today + 1)],
        "stale": now - updated > timedelta(seconds=120),
        "sensor_ok": state["sensor_ok"],
        "unassigned": unassigned,
        "algorithm": ALGORITHM,
    }
