# =============================================================================
# logger.py — Structured Logging Module
# =============================================================================
 
import logging
import sys
from datetime import datetime
from config import LOG_FILE, LOG_LEVEL
 
 
class ColorFormatter(logging.Formatter):
    """ANSI-colored console output for readability during development."""
    COLORS = {
        "DEBUG":    "\033[94m",   # blue
        "INFO":     "\033[92m",   # green
        "WARNING":  "\033[93m",   # yellow
        "ERROR":    "\033[91m",   # red
        "CRITICAL": "\033[95m",   # magenta
    }
    RESET = "\033[0m"
 
    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname:<8}{self.RESET}"
        return super().format(record)
 
 
def get_logger(name: str = "SolarTracker") -> logging.Logger:
    """
    Return a named logger with:
      - Colored console handler
      - Rotating file handler
    """
    logger = logging.getLogger(name)
 
    if logger.handlers:
        return logger  # already configured, avoid duplicate handlers
 
    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.DEBUG))
 
    # ── Console handler ───────────────────────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(
        ColorFormatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )
    )
    logger.addHandler(console_handler)
 
    # ── File handler ──────────────────────────────────────────────────────────
    try:
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(file_handler)
    except OSError as e:
        logger.warning(f"Could not open log file '{LOG_FILE}': {e}")
 
    return logger
 
 
# Module-level convenience logger
log = get_logger()