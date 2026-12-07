"""Raw-session queries and compact result cache shared by all measurement routes."""

from collections import OrderedDict
from threading import Lock
from fastapi import HTTPException
from backend.data.frames import frames
from backend.analysis.physiology import analyze, VERSION as ANALYSIS_VERSION


class Measurements:
    def __init__(self, database):
        self._database = database
        self._cache = OrderedDict()
        self._cache_lock = Lock()

    def sessions_for(self, device):
        return list(
            self._database().raw_inbox.aggregate(
                [
                    {"$match": {"meta.device_id": device}},
                    {
                        "$group": {
                            "_id": "$session_id",
                            "received_at": {"$max": "$ts"},
                            "packets": {"$sum": 1},
                        }
                    },
                    {"$sort": {"received_at": -1}},
                    {"$limit": 30},
                ]
            )
        )

    def session_result(self, device, session):
        packets = list(
            self._database()
            .raw_inbox.find({"meta.device_id": device, "session_id": session})
            .limit(201)
        )
        return self.result_from_packets(device, session, packets)

    def result_from_packets(self, device, session, packets):
        if not packets:
            raise HTTPException(404, "Phiên không còn dữ liệu raw hoặc chưa được nhận.")
        if len(packets) > 200:
            raise HTTPException(422, "Phiên vượt giới hạn xử lý của API.")
        received_at = max(p["ts"] for p in packets)
        cache_key = (device, session, len(packets), received_at, ANALYSIS_VERSION)
        with self._cache_lock:
            if cache_key in self._cache:
                self._cache.move_to_end(cache_key)
                return dict(self._cache[cache_key])
        samples, temps, info = frames(packets)
        result = analyze(samples, temps, info)
        temp = result["temperature"]["object"]
        response = {
            "session_id": session,
            "received_at": received_at,
            "complete": info["complete"],
            "samples": info["count"],
            "expected": info["expected"],
            "bpm": result["bpm"] if result["bpm_valid"] else None,
            "spo2": result["spo2"] if result["spo2_valid"] else None,
            "object_temp": temp["value"],
            "temperature_stable": temp["stable"],
            "reasons": result["reasons"],
            "calibration_status": "unvalidated",
            "analysis_version": ANALYSIS_VERSION,
        }
        with self._cache_lock:
            self._cache[cache_key] = response
            self._cache.move_to_end(cache_key)
            while len(self._cache) > 128:
                self._cache.popitem(last=False)
        return dict(response)

    def history(self, device, include_results=False):
        rows = self.sessions_for(device)
        summaries = [
            {
                "session_id": r["_id"],
                "received_at": r["received_at"],
                "packets": r["packets"],
            }
            for r in rows
        ]
        if not include_results or not rows:
            return summaries
        # One batch read for history, rather than 30 independent HTTP/DB round trips.
        eligible = [r["_id"] for r in rows if r["packets"] <= 200]
        grouped = {session: [] for session in eligible}
        if eligible:
            for packet in (
                self._database()
                .raw_inbox.find(
                    {"meta.device_id": device, "session_id": {"$in": eligible}}
                )
                .limit(6001)
            ):
                bucket = grouped[packet["session_id"]]
                if len(bucket) <= 200:
                    bucket.append(packet)
        for row in summaries:
            try:
                if row["packets"] > 200:
                    raise HTTPException(422, "Phiên vượt giới hạn xử lý của API.")
                row.update(
                    self.result_from_packets(
                        device, row["session_id"], grouped[row["session_id"]]
                    )
                )
            except HTTPException as error:
                # An expired/oversized session must not hide the rest of history.
                row.update(
                    bpm=None,
                    spo2=None,
                    object_temp=None,
                    complete=False,
                    temperature_stable=False,
                    reasons=[error.detail],
                    analysis_version=ANALYSIS_VERSION,
                    calibration_status="unvalidated",
                )
        return summaries
