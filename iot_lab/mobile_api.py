"""Android companion API. No firmware or physiology changes; collector stays independent."""
import hmac
import json
import os
import re
from datetime import datetime, timezone
import time

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError

import config  # Load existing .env without returning its contents.
from frames import frames
from monitoring import Monitor
from physiology import analyze
from storage import MongoStore
from alerts import queue_clear

DEVICE = re.compile(r"[A-Za-z0-9_-]{1,31}\Z")


class ScheduleInput(BaseModel):
    hour: str = Field(pattern=r"^\d{2}:\d{2}$")
    weekdays: list[int] = Field(min_length=1, max_length=7)
    grace_minutes: int = Field(ge=1, le=1440)
    enabled: bool = True


class CloseInput(BaseModel):
    outcome: str = Field(pattern=r"^(contacted|assisted|false_alarm)$")


class PushInput(BaseModel):
    token: str = Field(pattern=r"^(ExponentPushToken|ExpoPushToken)\[[A-Za-z0-9_-]+\]$", max_length=200)


def public(row):
    return {("id" if k == "_id" else k): v for k, v in row.items() if k != "digest"}


def create_app(store=None, accounts=None):
    app = FastAPI(title="Signal Lab Mobile", version="1.0.0", docs_url=None, redoc_url=None)
    app.state.store = store
    # Each access key belongs to one caregiver and an explicit list of devices.
    # No default credentials, public registration, or database credentials in the app.
    if accounts is None:
        try:
            accounts = json.loads(os.getenv("MOBILE_USERS", "{}"))
        except json.JSONDecodeError:
            raise RuntimeError("MOBILE_USERS must be valid JSON") from None
    if not isinstance(accounts, dict) or any(
        not isinstance(k, str) or len(k) < 32 or k.startswith("REPLACE_") or not isinstance(v, dict)
        or not isinstance(v.get("id"), str) or not v["id"]
        or not isinstance(v.get("name"), str) or not v["name"].strip()
        or not isinstance(v.get("devices"), list) or not v["devices"]
        or any(not isinstance(d, str) or not DEVICE.fullmatch(d) for d in v["devices"])
        for k, v in accounts.items()
    ):
        raise RuntimeError("MOBILE_USERS requires keys >=32 characters, id, name and device allowlists")
    if len({v["id"] for v in accounts.values()}) != len(accounts):
        raise RuntimeError("Caregiver IDs must be unique")
    auth = HTTPBearer(auto_error=False)

    def actor(credentials: HTTPAuthorizationCredentials | None = Depends(auth)):
        if credentials and credentials.scheme.lower() == "bearer":
            for key, value in accounts.items():
                if hmac.compare_digest(credentials.credentials.encode(), key.encode()):
                    return value
        raise HTTPException(401, "Mã truy cập không hợp lệ hoặc chưa được cấu hình.")

    def db():
        if app.state.store is None:
            app.state.store = MongoStore()
        return app.state.store.db

    def allowed(device, user):
        if device not in user["devices"]:
            raise HTTPException(403, "Bạn chưa được liên kết với thiết bị này.")

    def find_alert(device, event):
        row = db().alert_states.find_one({"device_id": device, "event_id": event})
        if not row:
            raise HTTPException(404, "Không tìm thấy sự cố.")
        return row

    def alert_view(row):
        care = db().mobile_care_cases.find_one({"_id": row["_id"]}) or {}
        command = db().alert_commands.find_one(
            {"device_id": row["device_id"], "event_id": row["event_id"]}, sort=[("created_at", -1)])
        silence_status = command.get("status") if command else None
        if command and silence_status in ("queued", "sent") and command["expires_at"] < time.time():
            silence_status = "unconfirmed"
        return {"id": row["_id"], "device_id": row["device_id"], "event_id": row["event_id"],
                "kind": row["kind"], "alarm_state": row["state"], "received_at": row["received_at"],
                "care_status": care.get("status", "open"), "accepted_by": care.get("accepted_by"),
                "accepted_name": care.get("accepted_name"), "accepted_at": care.get("accepted_at"),
                "closed_at": care.get("closed_at"), "outcome": care.get("outcome"),
                "silence_status": silence_status}

    def sessions_for(device):
        return list(db().raw_inbox.aggregate([
            {"$match": {"meta.device_id": device}},
            {"$group": {"_id": "$session_id", "received_at": {"$max": "$ts"}, "packets": {"$sum": 1}}},
            {"$sort": {"received_at": -1}}, {"$limit": 30}]))

    def session_result(device, session):
        packets = list(db().raw_inbox.find({"meta.device_id": device, "session_id": session}).limit(201))
        if not packets:
            raise HTTPException(404, "Phiên không còn dữ liệu raw hoặc chưa được nhận.")
        if len(packets) > 200:
            raise HTTPException(422, "Phiên vượt giới hạn xử lý của API.")
        samples, temps, info = frames(packets)
        result = analyze(samples, temps, info)
        temp = result["temperature"]["object"]
        return {"session_id": session, "received_at": max(p["ts"] for p in packets),
                "complete": info["complete"], "samples": info["count"], "expected": info["expected"],
                "bpm": result["bpm"] if result["bpm_valid"] else None,
                "spo2": result["spo2"] if result["spo2_valid"] else None,
                "object_temp": temp["value"], "temperature_stable": temp["stable"],
                "reasons": result["reasons"], "calibration_status": "unvalidated"}

    @app.exception_handler(PyMongoError)
    async def mongo_error(_request, _error):
        return JSONResponse(status_code=503, content={"detail": "Chưa kết nối được dữ liệu. Thử lại sau."})

    @app.get("/v1/profile")
    def profile(user=Depends(actor)):
        return {"id": user["id"], "name": user["name"], "devices": user["devices"],
                "push_enabled": os.getenv("MOBILE_PUSH_ENABLED", "false").lower() == "true"}

    @app.get("/v1/devices/{device}/overview")
    def overview(device: str, user=Depends(actor)):
        allowed(device, user)
        rows = sessions_for(device)
        heartbeat = db().monitor_state.find_one({"_id": "worker"})
        notices = list(db().notifications.find({"device_id": device}).sort("created_at", -1).limit(10))
        alerts = list(db().alert_states.find({"device_id": device}).sort("received_at", -1).limit(30))
        # There is currently NO durable device heartbeat or step firmware contract.
        return {"device_id": device, "device_status": "unknown", "timezone": "Asia/Bangkok",
                "latest": session_result(device, rows[0]["_id"]) if rows else None,
                "collector_heartbeat": heartbeat.get("heartbeat") if heartbeat else None,
                "alerts": [alert_view(r) for r in alerts], "notifications": [public(r) for r in notices],
                "steps": {"status": "unsupported", "total": None, "updated_at": None},
                "limits": Monitor(app.state.store).limits()}

    @app.get("/v1/devices/{device}/sessions")
    def sessions(device: str, user=Depends(actor)):
        allowed(device, user)
        return [{"session_id": r["_id"], "received_at": r["received_at"], "packets": r["packets"]} for r in sessions_for(device)]

    @app.get("/v1/devices/{device}/sessions/{session}")
    def measurement(device: str, session: str, user=Depends(actor)):
        allowed(device, user)
        if len(session) > 200:
            raise HTTPException(422, "Mã phiên quá dài.")
        return session_result(device, session)

    @app.post("/v1/devices/{device}/alerts/{event}/accept")
    def accept(device: str, event: str, user=Depends(actor)):
        allowed(device, user)
        row = find_alert(device, event)
        cases = db().mobile_care_cases
        cases.update_one({"_id": row["_id"]}, {"$setOnInsert": {
            "device_id": device, "event_id": event, "status": "open"}}, upsert=True)
        cases.update_one({"_id": row["_id"], "status": "open"}, {"$set": {
            "status": "accepted", "accepted_by": user["id"], "accepted_name": user["name"],
            "accepted_at": datetime.now(timezone.utc)}})
        care = cases.find_one({"_id": row["_id"]})
        if care.get("accepted_by") != user["id"] or care["status"] == "closed":
            raise HTTPException(409, "Sự cố đã được người khác tiếp nhận hoặc đã kết thúc.")
        return alert_view(row)

    @app.post("/v1/devices/{device}/alerts/{event}/close")
    def close(device: str, event: str, body: CloseInput, user=Depends(actor)):
        allowed(device, user)
        row = find_alert(device, event)
        updated = db().mobile_care_cases.update_one({"_id": row["_id"], "status": "accepted", "accepted_by": user["id"]},
            {"$set": {"status": "closed", "outcome": body.outcome, "closed_at": datetime.now(timezone.utc)}})
        if not updated.matched_count:
            care = db().mobile_care_cases.find_one({"_id": row["_id"]}) or {}
            if not (care.get("status") == "closed" and care.get("accepted_by") == user["id"] and care.get("outcome") == body.outcome):
                raise HTTPException(409, "Chỉ người đã tiếp nhận mới được kết thúc hỗ trợ.")
        # Deliberately does not queue clear_alarm or mutate ESP32 alarm state.
        return alert_view(row)

    @app.post("/v1/devices/{device}/alerts/{event}/silence")
    def silence(device: str, event: str, user=Depends(actor)):
        allowed(device, user)
        row = find_alert(device, event)
        if row["state"] != "active":
            raise HTTPException(409, "Báo động đã được tắt.")
        pending = db().alert_commands.find_one({"device_id": device, "event_id": event,
            "status": {"$in": ["queued", "sent"]}, "expires_at": {"$gte": time.time()}})
        if not pending:
            try:
                command_id = queue_clear(db(), device, event)
            except ValueError:
                raise HTTPException(409, "Báo động không còn hoạt động hoặc mã sự cố không hợp lệ.") from None
            db().alert_commands.update_one({"_id": command_id}, {"$set": {
                "requested_by": user["id"], "source": "mobile"}})
        # Return immediately after queuing; only the device can confirm actual clearance.
        return alert_view(row)

    @app.get("/v1/devices/{device}/schedules")
    def schedules(device: str, user=Depends(actor)):
        allowed(device, user)
        return [public(r) for r in db().schedules.find({"device_id": device}).sort("hour", 1)]

    @app.post("/v1/devices/{device}/schedules")
    def add_schedule(device: str, body: ScheduleInput, user=Depends(actor)):
        return save_schedule(device, body, user)

    def save_schedule(device, body, user, schedule_id=None):
        allowed(device, user)
        db()  # Initialize store before constructing Monitor.
        try:
            key = Monitor(app.state.store).save_schedule(device, body.hour, body.weekdays, body.grace_minutes, body.enabled, schedule_id)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        return public(db().schedules.find_one({"_id": key}))

    def check_schedule(device, schedule_id, user):
        allowed(device, user)
        if not db().schedules.find_one({"_id": schedule_id, "device_id": device}):
            raise HTTPException(404, "Không tìm thấy lịch đo.")

    @app.put("/v1/devices/{device}/schedules/{schedule_id}")
    def edit_schedule(device: str, schedule_id: str, body: ScheduleInput, user=Depends(actor)):
        check_schedule(device, schedule_id, user)
        return save_schedule(device, body, user, schedule_id)

    @app.delete("/v1/devices/{device}/schedules/{schedule_id}")
    def delete_schedule(device: str, schedule_id: str, user=Depends(actor)):
        check_schedule(device, schedule_id, user)
        Monitor(app.state.store).delete_schedule(schedule_id)
        return {"deleted": True}

    @app.post("/v1/devices/{device}/notifications/{notification}/read")
    def mark_read(device: str, notification: str, user=Depends(actor)):
        allowed(device, user)
        result = db().notifications.update_one({"_id": notification, "device_id": device}, {"$set": {"read": True}})
        if not result.matched_count:
            raise HTTPException(404, "Không tìm thấy thông báo.")
        return {"read": True}

    @app.post("/v1/push-token")
    def register_push(body: PushInput, user=Depends(actor)):
        db().mobile_push_tokens.update_one({"_id": body.token}, {"$set": {
            "actor_id": user["id"], "devices": user["devices"], "enabled": True,
            "updated_at": datetime.now(timezone.utc)}}, upsert=True)
        return {"registered": True}

    @app.delete("/v1/push-token")
    def unregister_push(body: PushInput, user=Depends(actor)):
        db().mobile_push_tokens.delete_one({"_id": body.token, "actor_id": user["id"]})
        return {"removed": True}

    return app


app = create_app()
