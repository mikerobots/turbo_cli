"""
Command Framework Library

Provides a plugin-style command system for CLI applications.

Features:
- Command registration and discovery
- Automatic help generation
- Command aliases and shortcuts
- Command validation
- Command history
- Shared command implementations
"""

from .api import (
    CommandManager,
    Command,
    CommandResult,
    CommandStatus,
    CommandContext,
    FunctionCommand,
    register_command,
    get_command_manager,
    create_command_manager,
    execute_command,
    list_commands,
)

__all__ = [
    'CommandManager',
    'Command',
    'CommandResult',
    'CommandStatus',
    'CommandContext',
    'FunctionCommand',
    'register_command',
    'get_command_manager',
    'create_command_manager',
    'execute_command',
    'list_commands',
]