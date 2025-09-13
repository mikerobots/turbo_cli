import os
import logging
from typing import Dict, Optional, Any
from pathlib import Path
from datetime import datetime
import json
from enum import Enum


class LogLevel(Enum):
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class LoggingManager:
    def __init__(self, logs_dir: str = "logs", default_level: LogLevel = LogLevel.INFO):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(exist_ok=True)
        self.default_level = default_level
        self.loggers: Dict[str, logging.Logger] = {}
        self.handlers: Dict[str, logging.FileHandler] = {}
        self._formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

    def create_logger(
        self,
        key: str,
        level: Optional[LogLevel] = None,
        formatter: Optional[logging.Formatter] = None
    ) -> logging.Logger:
        if key in self.loggers:
            return self.loggers[key]

        logger = logging.getLogger(f"logging_manager.{key}")
        logger.setLevel((level or self.default_level).value)
        logger.handlers.clear()

        log_file = self.logs_dir / f"{key}.log"
        handler = logging.FileHandler(log_file, encoding='utf-8')
        handler.setFormatter(formatter or self._formatter)

        logger.addHandler(handler)

        self.loggers[key] = logger
        self.handlers[key] = handler

        return logger

    def get_logger(self, key: str) -> Optional[logging.Logger]:
        return self.loggers.get(key)

    def log(
        self,
        key: str,
        message: str,
        level: LogLevel = LogLevel.INFO,
        **kwargs
    ) -> None:
        logger = self.get_logger(key)
        if not logger:
            logger = self.create_logger(key)

        if kwargs:
            message = f"{message} | {json.dumps(kwargs)}"

        logger.log(level.value, message)

    def debug(self, key: str, message: str, **kwargs) -> None:
        self.log(key, message, LogLevel.DEBUG, **kwargs)

    def info(self, key: str, message: str, **kwargs) -> None:
        self.log(key, message, LogLevel.INFO, **kwargs)

    def warning(self, key: str, message: str, **kwargs) -> None:
        self.log(key, message, LogLevel.WARNING, **kwargs)

    def error(self, key: str, message: str, **kwargs) -> None:
        self.log(key, message, LogLevel.ERROR, **kwargs)

    def critical(self, key: str, message: str, **kwargs) -> None:
        self.log(key, message, LogLevel.CRITICAL, **kwargs)

    def set_level(self, key: str, level: LogLevel) -> None:
        logger = self.get_logger(key)
        if logger:
            logger.setLevel(level.value)

    def set_formatter(self, key: str, formatter: logging.Formatter) -> None:
        handler = self.handlers.get(key)
        if handler:
            handler.setFormatter(formatter)

    def get_log_file_path(self, key: str) -> Optional[Path]:
        if key in self.loggers:
            return self.logs_dir / f"{key}.log"
        return None

    def list_loggers(self) -> list[str]:
        return list(self.loggers.keys())

    def close_logger(self, key: str) -> None:
        if key in self.handlers:
            self.handlers[key].close()
            del self.handlers[key]
        if key in self.loggers:
            logger = self.loggers[key]
            logger.handlers.clear()
            del self.loggers[key]

    def close_all(self) -> None:
        for key in list(self.loggers.keys()):
            self.close_logger(key)

    def rotate_log(self, key: str, max_size_mb: int = 10) -> None:
        log_path = self.get_log_file_path(key)
        if not log_path or not log_path.exists():
            return

        file_size_mb = log_path.stat().st_size / (1024 * 1024)
        if file_size_mb > max_size_mb:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            rotated_path = self.logs_dir / f"{key}_{timestamp}.log"
            log_path.rename(rotated_path)

            if key in self.handlers:
                self.close_logger(key)
                self.create_logger(key, level=LogLevel(self.loggers.get(key, self.default_level)))

    def clear_log(self, key: str) -> None:
        log_path = self.get_log_file_path(key)
        if log_path and log_path.exists():
            self.close_logger(key)
            log_path.unlink()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close_all()