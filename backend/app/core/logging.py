"""Structured JSON logging with PII/secret masking."""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

from app.core.config import get_settings
from app.core.masking import mask_mapping, mask_text


class JsonFormatter(logging.Formatter):
    _STANDARD = {
        "name",
        "msg",
        "args",
        "levelname",
        "levelno",
        "pathname",
        "filename",
        "module",
        "exc_info",
        "exc_text",
        "stack_info",
        "lineno",
        "funcName",
        "created",
        "msecs",
        "relativeCreated",
        "thread",
        "threadName",
        "processName",
        "process",
        "message",
        "asctime",
        "taskName",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": mask_text(record.getMessage()),
            "time": self.formatTime(record, self.datefmt),
        }
        extras = {
            key: value
            for key, value in record.__dict__.items()
            if key not in self._STANDARD and not key.startswith("_")
        }
        if extras:
            payload.update(mask_mapping(extras))
        if record.exc_info:
            payload["exc_info"] = mask_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    settings = get_settings()
    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
