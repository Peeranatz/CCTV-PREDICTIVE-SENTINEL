import sys
from pathlib import Path
from loguru import logger

def setup_logger(level="INFO", log_file="logs/sentinel.log",
                 rotation="10 MB", retention="7 days"):
    logger.remove()
    logger.add(sys.stderr, level=level, colorize=True,
        format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logger.add(log_file, level=level, rotation=rotation,
               retention=retention, encoding="utf-8",
               format="{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{line} — {message}")
    return logger