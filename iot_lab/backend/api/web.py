"""Serve the local dashboard and validate optional cross-origin settings."""

import os
from urllib.parse import urlsplit
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from backend import config


def configure_web(app):
    # Same-origin web is served here; mobile continues to use the existing /v1 API.
    # Cross-origin access is opt-in for a separately hosted web frontend.
    web_origins = [
        value.strip().rstrip("/")
        for value in os.getenv("MOBILE_WEB_ORIGINS", "").split(",")
        if value.strip()
    ]
    for origin in web_origins:
        parsed = urlsplit(origin)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.netloc
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
            or "*" in origin
        ):
            raise RuntimeError(
                "MOBILE_WEB_ORIGINS requires explicit HTTP(S) origins without paths or wildcards"
            )
    if web_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=web_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )
    web_directory = config.ROOT.parent / "web_dashboard" / "dist"
    if web_directory.is_dir():

        @app.get("/", include_in_schema=False)
        def web_home():
            return RedirectResponse("/web/")

        app.mount(
            "/web",
            StaticFiles(directory=str(web_directory), html=True),
            name="web-dashboard",
        )

        @app.middleware("http")
        async def web_headers(request, call_next):
            response = await call_next(request)
            if request.url.path.startswith("/web/"):
                response.headers["Cache-Control"] = "no-store"
                response.headers["X-Content-Type-Options"] = "nosniff"
                response.headers["Referrer-Policy"] = "no-referrer"
            return response
