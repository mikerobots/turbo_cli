"""
Configuration Manager Library

Provides simple, typed access to application configuration with validation support.
"""

from .api import (
    # Main class
    ConfigManager,

    # Types
    ConfigFormat,
    ConfigValue,

    # Convenience functions
    load_config,
    get_default_config,
    create_config
)

__all__ = [
    'ConfigManager',
    'ConfigFormat',
    'ConfigValue',
    'load_config',
    'get_default_config',
    'create_config'
]