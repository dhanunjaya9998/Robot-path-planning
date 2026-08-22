"""
logging_config.py – Centralized logging setup for the whole project.

Replaces scattered print() debugging with a proper, configurable logger.
Import and call setup_logging() once at program entry (main.py,
multi_robot_demo.py, benchmark.py) rather than in library modules.
"""
import logging
import sys


def setup_logging(level=logging.INFO, log_file: str | None = None):
    """Configure the root 'robot_path_planning' logger.

    Args:
        level: logging level, e.g. logging.DEBUG for verbose algorithm traces.
        log_file: optional path to also write logs to a file.
    """
    logger = logging.getLogger("robot_path_planning")
    logger.setLevel(level)
    logger.handlers.clear()

    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%H:%M:%S"
    )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)

    return logger
