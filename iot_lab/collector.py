"""Compatibility entrypoint; implementation lives in backend.ingestion.collector."""

import importlib
import runpy
import sys

if __name__ == "__main__":
    runpy.run_module("backend.ingestion.collector", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module("backend.ingestion.collector")
