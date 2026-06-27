from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path


SECRET_PATTERNS = [
    re.compile(
        r"((?:api[_ -]?key|client[_ -]?id|client[_ -]?secret|access[_ -]?token|refresh[_ -]?token|id[_ -]?token)"
        r"\s*[\"']?\s*[:=]\s*[\"']?)([^\"'\s,}]+)",
        re.IGNORECASE,
    ),
    re.compile(r"([?&]key=)([^&\s]+)", re.IGNORECASE),
    re.compile(r"(\bbearer\s+)([a-z0-9._~+/\-]+=*)", re.IGNORECASE),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
]
SECRET_VALUES: set[str] = set()


def register_secret_value(value: str | None) -> None:
    if value and len(value) >= 6:
        SECRET_VALUES.add(value)


def redact_secrets(message: str) -> str:
    redacted = message
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= 2:
            redacted = pattern.sub(r"\1[REDACTED]", redacted)
        else:
            redacted = pattern.sub("[REDACTED]", redacted)
    for value in SECRET_VALUES:
        redacted = redacted.replace(value, "[REDACTED]")
    return redacted


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = redact_secrets(record.getMessage())
        record.msg = message
        record.args = ()
        return True


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact_secrets(super().format(record))


def setup_logging(log_file: Path) -> logging.Logger:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("stream_popup_notifier")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        formatter = RedactingFormatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=512_000,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        file_handler.addFilter(RedactingFilter())
        logger.addHandler(file_handler)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.addFilter(RedactingFilter())
        logger.addHandler(console_handler)

    return logger
