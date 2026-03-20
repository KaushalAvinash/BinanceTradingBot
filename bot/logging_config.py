"""
logging_config.py — Structured logging setup for the trading bot.

Two handlers are configured:
  • Console  — INFO and above, human-readable
  • File     — DEBUG and above, timestamped, written to logs/trading_bot.log
"""

import logging
import logging.handlers
import os
from pathlib import Path


LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "trading_bot.log"
MAX_BYTES = 5 * 1024 * 1024   # 5 MB per file
BACKUP_COUNT = 3               # keep 3 rotated files


def setup_logging(log_level: str = "DEBUG") -> None:
    """
    Configure root logger with console + rotating-file handlers.

    Call once at application startup (cli.py does this).

    Args:
        log_level: Minimum level for the file handler (default DEBUG).
                   The console handler is always INFO.
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)  # allow everything; handlers filter

    # ------------------------------------------------------------------
    # Console handler — INFO and above, no timestamps for readability
    # ------------------------------------------------------------------
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(
        logging.Formatter("%(levelname)-8s %(name)s — %(message)s")
    )

    # ------------------------------------------------------------------
    # Rotating file handler — DEBUG and above, full timestamps
    # ------------------------------------------------------------------
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(getattr(logging, log_level.upper(), logging.DEBUG))
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s  %(levelname)-8s  %(name)-25s  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root.addHandler(console)
    root.addHandler(file_handler)

    logging.getLogger("urllib3").setLevel(logging.WARNING)  # reduce HTTP noise
