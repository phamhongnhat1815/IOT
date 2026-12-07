"""Streamlit alarm UI; durable commands live in services.alerts."""

import time
from backend.services.alerts import queue_clear


def render_alert_panel(st, store, auto=True):
    """Render before measurement selectors so alarm-only devices can be controlled."""

    @st.fragment(run_every="2s" if auto else None)
    def panel():
        from pymongo.errors import PyMongoError

        st.subheader("Cảnh báo SOS / nghi ngã")
        st.caption(
            "Phát hiện ngã thử nghiệm từ MPU6050. Thời gian bên dưới là lúc máy chủ nhận sự kiện."
        )
        try:
            rows = list(store.db.alert_states.find().sort("received_at", -1).limit(30))
            if not rows:
                st.info(
                    "Chưa nhận sự kiện SOS/ngã. Không có sự kiện không chứng minh thiết bị đang online."
                )
            for row in rows:
                with st.container(border=True):
                    label = "NGHI NGÃ" if row["kind"] == "fall" else "SOS"
                    st.write(
                        f'{row["device_id"]} · {label} · {row["received_at"].isoformat(timespec="seconds")}'
                    )
                    if row["state"] == "active":
                        st.error("Đã nhận báo động; chưa có xác nhận tắt từ thiết bị.")
                        if st.button("Yêu cầu tắt báo động", key="clear-" + row["_id"]):
                            queue_clear(store.db, row["device_id"], row["event_id"])
                            st.info(
                                "Đã tạo yêu cầu. Chờ collector gửi và ESP32 xác nhận, chưa coi là đã tắt."
                            )
                    else:
                        st.success("ESP32 đã xác nhận tắt báo động.")
                    commands = list(
                        store.db.alert_commands.find(
                            {"device_id": row["device_id"], "event_id": row["event_id"]}
                        )
                        .sort("created_at", -1)
                        .limit(1)
                    )
                    if commands:
                        c = commands[0]
                        status = c["status"]
                        if (
                            status in ("queued", "sent")
                            and c["expires_at"] < time.time()
                        ):
                            status = "unconfirmed"
                        st.caption(
                            {
                                "queued": "Chờ collector gửi lệnh",
                                "sent": "Đã gửi lệnh, chờ ESP32 xác nhận",
                                "confirmed": "ESP32 đã xác nhận lệnh",
                                "unconfirmed": "Hết hạn chờ; chưa xác nhận tắt. Có thể gửi lại.",
                            }[status]
                        )
            if st.button("Làm mới cảnh báo", key="refresh-alerts"):
                st.rerun(scope="fragment")
        except (PyMongoError, ValueError):
            st.error("Chưa đọc/gửi được cảnh báo. Kiểm tra MongoDB và quyền tài khoản.")

    panel()
