"""Structured JSON logging setup."""

import logging
import sys
from typing import Any

from app.core.config import get_settings


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "time": self.formatTime(record, self.datefmt),
        }
        if getattr(record, "correlation_id", None):
            payload["correlation_id"] = record.correlation_id
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        # Avoid logging obvious secrets if attached to record
        for key in ("password", "token", "api_key", "authorization"):
            if key in payload:
                payload[key] = "***"
        return str(payload).replace("'", '"')


def configure_logging() -> None:
    settings = get_settings()
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
