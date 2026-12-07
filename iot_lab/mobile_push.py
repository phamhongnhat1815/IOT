"""Compatibility entrypoint; implementation lives in backend.notifications.mobile_push."""

import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("backend.notifications.mobile_push", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module("backend.notifications.mobile_push")
