"""
Configuration Management API

Simple, clean interface for managing application configuration.
Provides typed access to configuration values with validation and defaults.
"""

from typing import Any, Dict, Optional, List, Union
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import json

# Import the existing base config
from base import Config as BaseConfig


class ConfigFormat(Enum):
    """Supported configuration file formats"""
    JSON = "json"
    YAML = "yaml"  # Future support
    TOML = "toml"  # Future support


@dataclass
class ConfigValue:
    """
    Typed configuration value with metadata

    Attributes:
        key: Configuration key (dot notation)
        value: The actual value
        default: Default value if not set
        description: Human-readable description
        validator: Optional validation function
    """
    key: str
    value: Any
    default: Any = None
    description: str = ""
    validator: Optional[callable] = None

    def validate(self) -> bool:
        """Validate the current value"""
        if self.validator:
            return self.validator(self.value)
        return True


class ConfigManager:
    """
    Enhanced configuration manager with typed access and validation

    Example:
        >>> config = ConfigManager()
        >>>
        >>> # Get values with defaults
        >>> port = config.get_int("llm_server.port", default=8080)
        >>>
        >>> # Get nested configuration
        >>> llm_config = config.get_section("llm_server")
        >>>
        >>> # Update configuration
        >>> config.set("app.debug", True)
        >>> config.save()
        >>>
        >>> # Watch for changes
        >>> config.watch(lambda: print("Config changed!"))
    """

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration manager

        Args:
            config_file: Path to configuration file (auto-detects if None)
        """
        # For testing purposes, we'll handle the singleton pattern differently
        # We'll directly manipulate the internal state instead of passing through __init__
        if config_file:
            # Force reset the singleton for testing
            BaseConfig._instance = None
            BaseConfig._config_data = None

            # Create instance first, then set the file
            self._config = BaseConfig()
            self._config.config_file = config_file
            self._config.reload()
        else:
            self._config = BaseConfig()

        self._watchers: List[callable] = []
        self._validators: Dict[str, callable] = {}

    # Core access methods

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value

        Args:
            key: Configuration key in dot notation (e.g., "app.name")
            default: Default value if key doesn't exist

        Returns:
            Configuration value or default

        Example:
            >>> config.get("app.name", "My App")
        """
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value

        Args:
            key: Configuration key in dot notation
            value: Value to set

        Example:
            >>> config.set("app.debug", True)
        """
        # Validate if validator exists
        if key in self._validators:
            if not self._validators[key](value):
                raise ValueError(f"Invalid value for {key}: {value}")

        self._config.set(key, value)
        self._notify_watchers()

    # Typed accessors

    def get_str(self, key: str, default: str = "") -> str:
        """Get string value"""
        value = self.get(key, default)
        return str(value) if value is not None else default

    def get_int(self, key: str, default: int = 0) -> int:
        """Get integer value"""
        value = self.get(key, default)
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    def get_float(self, key: str, default: float = 0.0) -> float:
        """Get float value"""
        value = self.get(key, default)
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get boolean value"""
        value = self.get(key, default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ('true', 'yes', '1', 'on')
        return bool(value)

    def get_list(self, key: str, default: Optional[List] = None) -> List:
        """Get list value"""
        value = self.get(key, default or [])
        if isinstance(value, list):
            return value
        return default or []

    def get_dict(self, key: str, default: Optional[Dict] = None) -> Dict:
        """Get dictionary value"""
        value = self.get(key, default or {})
        if isinstance(value, dict):
            return value
        return default or {}

    # Section management

    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get entire configuration section

        Args:
            section: Section name (e.g., "llm_server")

        Returns:
            Dictionary containing section configuration

        Example:
            >>> llm_config = config.get_section("llm_server")
            >>> print(llm_config["host"])
        """
        return self._config.get_section(section)

    def update_section(self, section: str, updates: Dict[str, Any]) -> None:
        """
        Update entire configuration section

        Args:
            section: Section name
            updates: Dictionary of updates to apply

        Example:
            >>> config.update_section("llm_server", {
            ...     "host": "newhost",
            ...     "port": 9000
            ... })
        """
        self._config.update_section(section, updates)
        self._notify_watchers()

    # File operations

    def reload(self) -> None:
        """
        Reload configuration from file

        Example:
            >>> config.reload()  # Refresh from disk
        """
        self._config.reload()
        self._notify_watchers()

    def save(self) -> None:
        """
        Save configuration to file

        Example:
            >>> config.set("app.name", "New Name")
            >>> config.save()  # Persist to disk
        """
        self._config.save()

    def export(self, path: str, format: ConfigFormat = ConfigFormat.JSON) -> None:
        """
        Export configuration to file

        Args:
            path: Export file path
            format: Export format (currently only JSON)

        Example:
            >>> config.export("backup.json")
        """
        if format == ConfigFormat.JSON:
            with open(path, 'w') as f:
                json.dump(self.to_dict(), f, indent=4)
        else:
            raise NotImplementedError(f"Format {format} not yet supported")

    # Validation

    def add_validator(self, key: str, validator: callable) -> None:
        """
        Add validator for configuration key

        Args:
            key: Configuration key
            validator: Function that returns True if valid

        Example:
            >>> config.add_validator(
            ...     "llm_server.port",
            ...     lambda x: 1 <= x <= 65535
            ... )
        """
        self._validators[key] = validator

    def validate(self) -> Dict[str, bool]:
        """
        Validate all configuration values

        Returns:
            Dictionary of key: is_valid pairs

        Example:
            >>> results = config.validate()
            >>> if not all(results.values()):
            ...     print("Invalid configuration!")
        """
        results = {}
        for key, validator in self._validators.items():
            value = self.get(key)
            results[key] = validator(value) if value is not None else True
        return results

    # Watch for changes

    def watch(self, callback: callable) -> None:
        """
        Register callback for configuration changes

        Args:
            callback: Function to call when config changes

        Example:
            >>> config.watch(lambda: print("Config updated!"))
        """
        self._watchers.append(callback)

    def _notify_watchers(self) -> None:
        """Notify all registered watchers"""
        for watcher in self._watchers:
            try:
                watcher()
            except Exception:
                pass  # Ignore watcher errors

    # Utility methods

    def to_dict(self) -> Dict[str, Any]:
        """
        Get entire configuration as dictionary

        Returns:
            Complete configuration dictionary
        """
        return self._config._config_data.copy()

    def keys(self) -> List[str]:
        """
        Get all configuration keys (flattened)

        Returns:
            List of all keys in dot notation

        Example:
            >>> keys = config.keys()
            >>> print(keys)  # ["app.name", "app.version", ...]
        """
        def flatten_keys(data: Dict, prefix: str = "") -> List[str]:
            keys = []
            for key, value in data.items():
                full_key = f"{prefix}.{key}" if prefix else key
                if isinstance(value, dict):
                    keys.extend(flatten_keys(value, full_key))
                else:
                    keys.append(full_key)
            return keys

        return flatten_keys(self.to_dict())

    def has(self, key: str) -> bool:
        """
        Check if configuration key exists

        Args:
            key: Configuration key to check

        Returns:
            True if key exists

        Example:
            >>> if config.has("llm_server.host"):
            ...     print("LLM server configured")
        """
        return self.get(key) is not None

    # Common configuration properties

    @property
    def config_file(self) -> str:
        """Get configuration file path"""
        return self._config.config_file

    @property
    def app_name(self) -> str:
        """Get application name"""
        return self._config.app_name

    @property
    def debug_mode(self) -> bool:
        """Check if debug mode is enabled"""
        return self._config.debug_mode

    @property
    def log_level(self) -> str:
        """Get logging level"""
        return self._config.log_level


# Convenience functions

def load_config(path: Optional[str] = None) -> ConfigManager:
    """
    Load configuration from file

    Args:
        path: Configuration file path (auto-detect if None)

    Returns:
        ConfigManager instance

    Example:
        >>> config = load_config("config.json")
        >>> print(config.app_name)
    """
    return ConfigManager(path)


def get_default_config() -> Dict[str, Any]:
    """
    Get default configuration template

    Returns:
        Dictionary with default configuration structure

    Example:
        >>> defaults = get_default_config()
        >>> print(json.dumps(defaults, indent=2))
    """
    return {
        "app": {
            "name": "CLI Application",
            "version": "1.0.0",
            "debug": False
        },
        "llm_server": {
            "host": "localhost",
            "port": 8080,
            "endpoint": "/v1/chat/completions",
            "model": "default",
            "temperature": 0.7,
            "max_tokens": 2048,
            "stream": True
        },
        "logging": {
            "enabled": True,
            "level": "INFO",
            "file": "app.log",
            "log_dir": "logs"
        },
        "ui": {
            "max_input_lines": 10,
            "history_size": 100,
            "color_scheme": "default"
        }
    }


def create_config(path: str, data: Optional[Dict[str, Any]] = None) -> None:
    """
    Create new configuration file

    Args:
        path: File path to create
        data: Configuration data (uses defaults if None)

    Example:
        >>> create_config("new_config.json", {
        ...     "app": {"name": "My App"}
        ... })
    """
    config_data = get_default_config()
    if data:
        # Deep merge with defaults
        def deep_merge(base: Dict, updates: Dict) -> Dict:
            for key, value in updates.items():
                if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                    deep_merge(base[key], value)
                else:
                    base[key] = value
            return base

        deep_merge(config_data, data)

    with open(path, 'w') as f:
        json.dump(config_data, f, indent=4)


# Export public API
__all__ = [
    # Main class
    'ConfigManager',

    # Types
    'ConfigFormat',
    'ConfigValue',

    # Functions
    'load_config',
    'get_default_config',
    'create_config'
]