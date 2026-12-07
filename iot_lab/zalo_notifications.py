"""Compatibility entrypoint; implementation lives in backend.notifications.zalo_notifications."""

import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("backend.notifications.zalo_notifications", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module(
        "backend.notifications.zalo_notifications"
    )
