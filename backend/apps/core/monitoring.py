import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

_HEADER_SECRET_PATTERN = re.compile(r"(?i)\b(authorization|cookie)(\s*[:=]\s*)[^\r\n]*")
_SECRET_PATTERN = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key)" r"(\s*[:=]\s*)([^\s,;]+)"
)
_EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_BD_PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?8801[3-9]\d{8}|01[3-9]\d{8})(?!\d)")


def _redact_log_message(message: str) -> str:
    message = _HEADER_SECRET_PATTERN.sub(r"\1\2[REDACTED]", message)
    message = _SECRET_PATTERN.sub(r"\1\2[REDACTED]", message)
    message = _EMAIL_PATTERN.sub("[REDACTED]", message)
    return _BD_PHONE_PATTERN.sub("[REDACTED]", message)


class StructuredJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=UTC,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact_log_message(record.getMessage()),
        }
        if record.exc_info and record.exc_info[0]:
            payload["exception_type"] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=True)


def scrub_sentry_event(
    event: dict[str, Any],
    hint: dict[str, Any],
) -> dict[str, Any]:
    del hint
    for key in ("user", "request", "extra", "breadcrumbs"):
        event.pop(key, None)

    contexts = event.get("contexts")
    if isinstance(contexts, dict):
        contexts.pop("user", None)
        contexts.pop("device", None)

    return event
