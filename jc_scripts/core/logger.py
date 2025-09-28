# logger_config.py
import logging
import sys
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler

def setup_logger(
    log_file: str = "app.log",
    rotate_by: str = "size",  # "size" or "time"
    max_bytes: int = 5 * 1024 * 1024,  # 5 MB per log file
    backup_count: int = 5              # Keep last 5 log files
) -> logging.Logger:
    """
    Configure and return a global logger for the entire project with rotation.
    
    :param log_file: Base filename for logs
    :param rotate_by: Rotation type ("size" or "time")
    :param max_bytes: Max file size before rotation (for size-based)
    :param backup_count: Number of old log files to keep
    """
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)

    if logger.hasHandlers():
        return logger  # Prevent duplicate handlers

    # Log format
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(filename)s:%(lineno)d | %(funcName)s() | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler (INFO+)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler with rotation
    if rotate_by == "size":
        file_handler = RotatingFileHandler(
            log_file, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
        )
    elif rotate_by == "time":
        file_handler = TimedRotatingFileHandler(
            log_file, when="midnight", interval=1, backupCount=backup_count, encoding="utf-8"
        )
    else:
        raise ValueError("rotate_by must be 'size' or 'time'")

    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


# Initialize once
log = setup_logger()