"""Logging configuration for eSim Automated Tool Manager."""

import logging
import os
from pathlib import Path
from typing import Optional


_LOGGER_INITIALIZED = False


def setup_logger(
    log_file: Optional[str] = None,
    level: int = logging.INFO,
    console_output: bool = True
) -> logging.Logger:
    """Configures and returns the central logger for the application."""
    global _LOGGER_INITIALIZED
    logger = logging.getLogger("esim_tool_manager")
    
    if _LOGGER_INITIALIZED:
        logger.setLevel(level)
        return logger

    logger.setLevel(level)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] [%(name)s:%(funcName)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    if not log_file:
        base_dir = Path(__file__).resolve().parent.parent
        log_dir = base_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = str(log_dir / "esim_manager.log")

    try:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as exc:
        logger.warning("Could not set up file handler for logger: %s", exc)

    _LOGGER_INITIALIZED = True
    return logger


def get_logger() -> logging.Logger:
    """Gets the existing logger or initializes a default one."""
    global _LOGGER_INITIALIZED
    if not _LOGGER_INITIALIZED:
        return setup_logger()
    return logging.getLogger("esim_tool_manager")
