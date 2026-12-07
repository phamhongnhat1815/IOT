"""ASGI entrypoint: python -m uvicorn mobile_api:app."""

from backend.api.app import app, create_app

__all__ = ["app", "create_app"]
