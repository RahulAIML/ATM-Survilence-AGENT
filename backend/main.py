"""Compatibility shim: `uvicorn main:app` still works after the AwareX refactor."""

from app.main import app  # noqa: F401
