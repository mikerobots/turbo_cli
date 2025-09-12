import json
import os
from typing import Any, Dict, Optional
from pathlib import Path


class Config:
    _instance = None
    _config_data = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, config_file: str = None):
        if self._config_data is None:
            if config_file is None:
                config_file = self._find_config_file()
            self.config_file = config_file
            self.reload()
    
    def _find_config_file(self) -> str:
        search_paths = [
            Path.cwd() / "config.json",
            Path.home() / ".cli_config.json",
            Path(__file__).parent.parent / "config.json",
        ]
        
        for path in search_paths:
            if path.exists():
                return str(path)
        
        default_path = Path.cwd() / "config.json"
        self._create_default_config(default_path)
        return str(default_path)
    
    def _create_default_config(self, path: Path):
        default_config = {
            "app": {
                "name": "CLI Chat Application",
                "version": "1.0.0",
                "debug": False
            },
            "ui": {
                "color_scheme": "default",
                "max_input_lines": 10,
                "history_size": 100,
                "scroll_buffer": 1000
            },
            "ai": {
                "provider": "mock",
                "model": "gpt-4",
                "temperature": 0.7,
                "max_tokens": 2000,
                "api_key": "",
                "api_endpoint": ""
            },
            "logging": {
                "enabled": True,
                "level": "INFO",
                "file": "cli_app.log",
                "max_size_mb": 10,
                "backup_count": 5,
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            },
            "messaging": {
                "filters_enabled": True,
                "filters_directory": "messaging/filters",
                "max_conversation_length": 50,
                "system_prompt": "You are a helpful assistant."
            },
            "shortcuts": {
                "send_message": "Enter",
                "new_line": "Shift+Enter",
                "clear_input": "Ctrl+U",
                "quit": "Ctrl+C",
                "scroll_up": "PageUp",
                "scroll_down": "PageDown"
            }
        }
        
        with open(path, 'w') as f:
            json.dump(default_config, f, indent=4)
    
    def reload(self):
        try:
            with open(self.config_file, 'r') as f:
                self._config_data = json.load(f)
        except FileNotFoundError:
            self._config_data = {}
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in config file: {e}")
    
    def save(self):
        with open(self.config_file, 'w') as f:
            json.dump(self._config_data, f, indent=4)
    
    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self._config_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        keys = key.split('.')
        data = self._config_data
        
        for k in keys[:-1]:
            if k not in data:
                data[k] = {}
            data = data[k]
        
        data[keys[-1]] = value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        return self.get(section, {})
    
    def update_section(self, section: str, updates: Dict[str, Any]):
        current = self.get_section(section)
        current.update(updates)
        self.set(section, current)
    
    @property
    def app_name(self) -> str:
        return self.get("app.name", "CLI App")
    
    @property
    def debug_mode(self) -> bool:
        return self.get("app.debug", False)
    
    @property
    def log_level(self) -> str:
        return self.get("logging.level", "INFO")
    
    @property
    def log_file(self) -> str:
        return self.get("logging.file", "app.log")
    
    @property
    def ai_provider(self) -> str:
        return self.get("ai.provider", "mock")
    
    @property
    def ai_model(self) -> str:
        return self.get("ai.model", "gpt-4")
    
    @property
    def system_prompt(self) -> str:
        return self.get("messaging.system_prompt", "You are a helpful assistant.")
    
    def __repr__(self) -> str:
        return f"Config(file='{self.config_file}')"
    
    def __str__(self) -> str:
        return json.dumps(self._config_data, indent=2)