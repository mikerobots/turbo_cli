import logging
import logging.handlers
import os
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path
import json


class LogCategory:
    SYSTEM = "SYSTEM"
    UI = "UI"
    AI = "AI"
    MESSAGE = "MESSAGE"
    FILTER = "FILTER"
    CONFIG = "CONFIG"
    ERROR = "ERROR"
    DEBUG = "DEBUG"
    PERFORMANCE = "PERFORMANCE"
    USER_ACTION = "USER_ACTION"


class AppLogger:
    _instance = None
    _loggers: Dict[str, logging.Logger] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AppLogger, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self.config = config or self._get_default_config()
            self.log_dir = Path(self.config.get("log_dir", "logs"))
            self.log_dir.mkdir(exist_ok=True)
            self._setup_loggers()
    
    def _get_default_config(self) -> Dict[str, Any]:
        return {
            "enabled": True,
            "level": "INFO",
            "file": "cli_app.log",
            "log_dir": "logs",
            "max_size_mb": 10,
            "backup_count": 5,
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "date_format": "%Y-%m-%d %H:%M:%S",
            "separate_categories": True,
            "console_output": False
        }
    
    def _setup_loggers(self):
        if not self.config.get("enabled", True):
            return
        
        base_formatter = logging.Formatter(
            self.config.get("format"),
            datefmt=self.config.get("date_format")
        )
        
        log_level = getattr(logging, self.config.get("level", "INFO"))
        
        if self.config.get("separate_categories", True):
            for category in vars(LogCategory).values():
                if not isinstance(category, str) or category.startswith('_'):
                    continue
                
                logger_name = f"cli.{category.lower()}"
                logger = logging.getLogger(logger_name)
                logger.setLevel(log_level)
                logger.handlers.clear()
                
                log_file = self.log_dir / f"{category.lower()}.log"
                handler = logging.handlers.RotatingFileHandler(
                    log_file,
                    maxBytes=self.config.get("max_size_mb", 10) * 1024 * 1024,
                    backupCount=self.config.get("backup_count", 5)
                )
                handler.setFormatter(base_formatter)
                logger.addHandler(handler)
                
                if self.config.get("console_output", False):
                    console_handler = logging.StreamHandler()
                    console_handler.setFormatter(base_formatter)
                    logger.addHandler(console_handler)
                
                self._loggers[category] = logger
        else:
            main_logger = logging.getLogger("cli")
            main_logger.setLevel(log_level)
            main_logger.handlers.clear()
            
            log_file = self.log_dir / self.config.get("file", "cli_app.log")
            handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=self.config.get("max_size_mb", 10) * 1024 * 1024,
                backupCount=self.config.get("backup_count", 5)
            )
            handler.setFormatter(base_formatter)
            main_logger.addHandler(handler)
            
            if self.config.get("console_output", False):
                console_handler = logging.StreamHandler()
                console_handler.setFormatter(base_formatter)
                main_logger.addHandler(console_handler)
            
            for category in vars(LogCategory).values():
                if not isinstance(category, str) or category.startswith('_'):
                    continue
                self._loggers[category] = main_logger
    
    def log(self, category: str, level: str, message: str, **kwargs):
        if not self.config.get("enabled", True):
            return
        
        logger = self._loggers.get(category, logging.getLogger("cli"))
        
        extra_data = ""
        if kwargs:
            extra_data = f" | {json.dumps(kwargs, default=str)}"
        
        full_message = f"[{category}] {message}{extra_data}"
        
        if level == "DEBUG":
            logger.debug(full_message)
        elif level == "INFO":
            logger.info(full_message)
        elif level == "WARNING":
            logger.warning(full_message)
        elif level == "ERROR":
            logger.error(full_message)
        elif level == "CRITICAL":
            logger.critical(full_message)
    
    def debug(self, category: str, message: str, **kwargs):
        self.log(category, "DEBUG", message, **kwargs)
    
    def info(self, category: str, message: str, **kwargs):
        self.log(category, "INFO", message, **kwargs)
    
    def warning(self, category: str, message: str, **kwargs):
        self.log(category, "WARNING", message, **kwargs)
    
    def error(self, category: str, message: str, **kwargs):
        self.log(category, "ERROR", message, **kwargs)
    
    def critical(self, category: str, message: str, **kwargs):
        self.log(category, "CRITICAL", message, **kwargs)
    
    def log_system_event(self, event: str, **details):
        self.info(LogCategory.SYSTEM, event, **details)
    
    def log_ui_event(self, event: str, **details):
        self.info(LogCategory.UI, event, **details)
    
    def log_ai_request(self, prompt: str, model: str = None, **details):
        self.info(LogCategory.AI, "Request sent", prompt=prompt[:100], model=model, **details)
    
    def log_ai_response(self, response: str, duration_ms: float = None, **details):
        self.info(LogCategory.AI, "Response received", 
                 response_preview=response[:100], duration_ms=duration_ms, **details)
    
    def log_message(self, role: str, content: str, **details):
        self.info(LogCategory.MESSAGE, f"Message from {role}", 
                 content_preview=content[:100], **details)
    
    def log_filter_applied(self, filter_name: str, before_count: int, after_count: int):
        self.info(LogCategory.FILTER, f"Filter applied: {filter_name}", 
                 before=before_count, after=after_count)
    
    def log_config_change(self, key: str, old_value: Any, new_value: Any):
        self.info(LogCategory.CONFIG, f"Configuration changed: {key}", 
                 old=old_value, new=new_value)
    
    def log_error(self, error: Exception, context: str = None):
        self.error(LogCategory.ERROR, f"Error in {context or 'unknown context'}", 
                  error_type=type(error).__name__, error_message=str(error))
    
    def log_performance(self, operation: str, duration_ms: float, **details):
        self.info(LogCategory.PERFORMANCE, f"Operation: {operation}", 
                 duration_ms=duration_ms, **details)
    
    def log_user_action(self, action: str, **details):
        self.info(LogCategory.USER_ACTION, action, **details)
    
    def get_recent_logs(self, category: str = None, limit: int = 100) -> list:
        logs = []
        
        if category:
            log_files = [self.log_dir / f"{category.lower()}.log"]
        else:
            log_files = list(self.log_dir.glob("*.log"))
        
        for log_file in log_files:
            if log_file.exists():
                with open(log_file, 'r') as f:
                    file_logs = f.readlines()[-limit:]
                    logs.extend(file_logs)
        
        return logs[-limit:]
    
    def clear_logs(self, category: str = None):
        if category:
            log_file = self.log_dir / f"{category.lower()}.log"
            if log_file.exists():
                log_file.unlink()
        else:
            for log_file in self.log_dir.glob("*.log"):
                log_file.unlink()
    
    def archive_logs(self, archive_name: str = None):
        if archive_name is None:
            archive_name = f"logs_archive_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        archive_dir = self.log_dir / "archives"
        archive_dir.mkdir(exist_ok=True)
        
        import shutil
        import zipfile
        
        archive_path = archive_dir / f"{archive_name}.zip"
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for log_file in self.log_dir.glob("*.log"):
                zf.write(log_file, log_file.name)
        
        return str(archive_path)


def get_logger(config: Optional[Dict[str, Any]] = None) -> AppLogger:
    return AppLogger()