"""Vercel's standard FastAPI entrypoint when the project root is backend/."""

from app.main import app

__all__ = ["app"]
