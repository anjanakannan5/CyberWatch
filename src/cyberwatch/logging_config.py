"""
CyberWatch – Structured logging configuration.

Call ``setup_logging()`` once at application start-up (e.g. in main() of each
entry-point module).  All subsequent ``logging.getLogger(__name__)`` calls will
automatically pick up the configured handlers and formatters.
"""

from __future__ import annotations

import logging
import logging.handlers
import os
import sys
from pathlib import Path


# ── JSON-friendly formatter ───────────────────────────────────────────────────

class _JsonFormatter(logging.Formatter):
    """
    Emits each log record as a single JSON line.  This makes logs easy to
    ingest into log-aggregation systems (e.g. ELK, Cloud Logging).
    """

    def format(self, record: logging.LogRecord) -> str:
        import json
        import traceback

        payload: dict = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineno": record.lineno,
        }

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        if hasattr(record, "extra"):
            payload.update(record.extra)  # type: ignore[arg-type]

        return json.dumps(payload, default=str, ensure_ascii=False)


# ── Public API ────────────────────────────────────────────────────────────────

def setup_logging(
    log_level: str | None = None,
    log_file: str | Path | None = None,
    use_json: bool = False,
) -> None:
    """
    Configure the root logger with both console and (optionally) file handlers.

    Args:
        log_level:  Override the log level (default: read from LOG_LEVEL env var,
                    falling back to "INFO").
        log_file:   Path to the log file.  Defaults to ``logs/cyberwatch.log``
                    relative to the project root.
        use_json:   When True, emit JSON-formatted log lines.
    """
    level_str = (log_level or os.environ.get("LOG_LEVEL", "INFO")).upper()
    level = getattr(logging, level_str, logging.INFO)

    # Resolve log file path
    if log_file is None:
        project_root = Path(__file__).resolve().parent.parent.parent
        log_file = project_root / "logs" / "cyberwatch.log"

    log_file = Path(log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # ── Formatters ────────────────────────────────────────────────────────────
    plain_fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt = "%Y-%m-%dT%H:%M:%S"

    if use_json:
        console_formatter = _JsonFormatter(datefmt=datefmt)
        file_formatter = _JsonFormatter(datefmt=datefmt)
    else:
        console_formatter = logging.Formatter(plain_fmt, datefmt=datefmt)
        file_formatter = logging.Formatter(plain_fmt, datefmt=datefmt)

    # ── Console handler ───────────────────────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)

    # ── Rotating file handler (10 MB × 5 backups) ─────────────────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(file_formatter)

    # ── Root logger ───────────────────────────────────────────────────────────
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Avoid adding duplicate handlers if called more than once
    if not root_logger.handlers:
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)
    else:
        root_logger.handlers.clear()
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)

    # Silence overly verbose third-party loggers
    for noisy in ("py4j", "pyspark", "kafka", "urllib3", "werkzeug"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging initialised — level=%s, file=%s", level_str, log_file
    )


def get_logger(name: str) -> logging.Logger:
    """Convenience wrapper: returns a named logger."""
    return logging.getLogger(name)
