"""Compatibility entrypoint; implementation lives in backend.legacy.web."""

import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("backend.legacy.web", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module("backend.legacy.web")
