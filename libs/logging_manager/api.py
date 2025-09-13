from typing import Optional, Dict, Any
import logging
from pathlib import Path
from .base.manager import LoggingManager, LogLevel

_default_manager: Optional[LoggingManager] = None


def init(logs_dir: str = "logs", default_level: LogLevel = LogLevel.INFO) -> LoggingManager:
    global _default_manager
    _default_manager = LoggingManager(logs_dir, default_level)
    return _default_manager


def get_manager() -> LoggingManager:
    global _default_manager
    if _default_manager is None:
        _default_manager = LoggingManager()
    return _default_manager


def create_logger(
    key: str,
    level: Optional[LogLevel] = None,
    formatter: Optional[logging.Formatter] = None
) -> logging.Logger:
    return get_manager().create_logger(key, level, formatter)


def get_logger(key: str) -> Optional[logging.Logger]:
    return get_manager().get_logger(key)


def log(
    key: str,
    message: str,
    level: LogLevel = LogLevel.INFO,
    **kwargs
) -> None:
    get_manager().log(key, message, level, **kwargs)


def debug(key: str, message: str, **kwargs) -> None:
    get_manager().debug(key, message, **kwargs)


def info(key: str, message: str, **kwargs) -> None:
    get_manager().info(key, message, **kwargs)


def warning(key: str, message: str, **kwargs) -> None:
    get_manager().warning(key, message, **kwargs)


def error(key: str, message: str, **kwargs) -> None:
    get_manager().error(key, message, **kwargs)


def critical(key: str, message: str, **kwargs) -> None:
    get_manager().critical(key, message, **kwargs)


def set_level(key: str, level: LogLevel) -> None:
    get_manager().set_level(key, level)


def set_formatter(key: str, formatter: logging.Formatter) -> None:
    get_manager().set_formatter(key, formatter)


def get_log_file_path(key: str) -> Optional[Path]:
    return get_manager().get_log_file_path(key)


def list_loggers() -> list[str]:
    return get_manager().list_loggers()


def close_logger(key: str) -> None:
    get_manager().close_logger(key)


def close_all() -> None:
    get_manager().close_all()


def rotate_log(key: str, max_size_mb: int = 10) -> None:
    get_manager().rotate_log(key, max_size_mb)


def clear_log(key: str) -> None:
    get_manager().clear_log(key)


def clear_all_logs() -> None:
    manager = get_manager()
    for key in manager.list_loggers():
        manager.clear_log(key)


def reset_all() -> None:
    global _default_manager
    if _default_manager:
        _default_manager.close_all()
        for key in _default_manager.list_loggers():
            _default_manager.clear_log(key)
        _default_manager = None


def create_custom_formatter(
    fmt: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt: str = '%Y-%m-%d %H:%M:%S'
) -> logging.Formatter:
    return logging.Formatter(fmt, datefmt=datefmt)


__all__ = [
    'init',
    'get_manager',
    'create_logger',
    'get_logger',
    'log',
    'debug',
    'info',
    'warning',
    'error',
    'critical',
    'set_level',
    'set_formatter',
    'get_log_file_path',
    'list_loggers',
    'close_logger',
    'close_all',
    'rotate_log',
    'clear_log',
    'clear_all_logs',
    'reset_all',
    'create_custom_formatter',
    'LogLevel',
    'LoggingManager'
]