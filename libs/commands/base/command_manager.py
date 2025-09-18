"""
Command manager for handling command execution and management.
"""

from typing import Dict, List, Optional, Any, Callable
import json
from pathlib import Path

from .command import Command, CommandResult, CommandStatus, FunctionCommand
from .command_registry import CommandRegistry
from .command_context import CommandContext


class CommandManager:
    """Manages command registration, discovery, and execution."""

    def __init__(self, context: Optional[CommandContext] = None):
        """Initialize command manager.

        Args:
            context: Default command context
        """
        self.registry = CommandRegistry()
        self.context = context or CommandContext()
        self.history: List[str] = []
        self.max_history = 100

        # Command hooks
        self.pre_execute_hook: Optional[Callable[[str, List[str]], bool]] = None
        self.post_execute_hook: Optional[Callable[[str, CommandResult], None]] = None

    def register_command(self, command: Command) -> bool:
        """Register a command.

        Args:
            command: Command to register

        Returns:
            True if registered successfully
        """
        return self.registry.register(command)

    def register_function(self, name: str, func: Callable,
                         description: str = "", aliases: Optional[List[str]] = None) -> bool:
        """Register a function as a command.

        Args:
            name: Command name
            func: Function to wrap
            description: Command description
            aliases: Command aliases

        Returns:
            True if registered successfully
        """
        command = FunctionCommand(name, func, description, aliases)
        return self.register_command(command)

    def unregister_command(self, name: str) -> bool:
        """Unregister a command.

        Args:
            name: Command name

        Returns:
            True if unregistered successfully
        """
        return self.registry.unregister(name)

    def execute(self, command_line: str,
                context: Optional[CommandContext] = None) -> CommandResult:
        """Execute a command line.

        Args:
            command_line: Full command line (e.g., "/help arg1 arg2")
            context: Command context (uses default if not provided)

        Returns:
            CommandResult from execution
        """
        # Parse command line
        if not command_line.startswith('/'):
            return CommandResult(
                CommandStatus.ERROR,
                message="Commands must start with '/'"
            )

        parts = command_line[1:].split()
        if not parts:
            return CommandResult(
                CommandStatus.ERROR,
                message="No command specified"
            )

        command_name = parts[0]
        args = parts[1:]

        return self.execute_command(command_name, args, context)

    def execute_command(self, name: str, args: List[str],
                       context: Optional[CommandContext] = None) -> CommandResult:
        """Execute a specific command.

        Args:
            name: Command name
            args: Command arguments
            context: Command context

        Returns:
            CommandResult from execution
        """
        # Get command
        command = self.registry.get(name)
        if not command:
            suggestions = self.registry.get_commands_by_prefix(name)
            if suggestions:
                return CommandResult(
                    CommandStatus.ERROR,
                    message=f"Unknown command: {name}. Did you mean: {', '.join(suggestions)}?"
                )
            return CommandResult(
                CommandStatus.ERROR,
                message=f"Unknown command: {name}"
            )

        # Use provided context or default
        ctx = context or self.context

        # Pre-execute hook
        if self.pre_execute_hook:
            if not self.pre_execute_hook(name, args):
                return CommandResult(
                    CommandStatus.CANCELLED,
                    message="Command cancelled by pre-execute hook"
                )

        # Validate arguments
        error = command.validate_args(args)
        if error:
            return CommandResult(
                CommandStatus.ERROR,
                message=error
            )

        # Execute command
        try:
            result = command.execute(args, ctx)
        except Exception as e:
            result = CommandResult(
                CommandStatus.ERROR,
                message=f"Command execution failed: {str(e)}",
                error=e
            )

        # Add to history
        self.add_to_history(f"/{name} {' '.join(args)}".strip())

        # Post-execute hook
        if self.post_execute_hook:
            self.post_execute_hook(name, result)

        return result

    def list_commands(self, include_hidden: bool = False) -> List[str]:
        """List all available commands.

        Args:
            include_hidden: Whether to include hidden commands

        Returns:
            List of command names
        """
        return self.registry.list_commands(include_hidden)

    def get_command(self, name: str) -> Optional[Command]:
        """Get a command by name.

        Args:
            name: Command name or alias

        Returns:
            Command if found
        """
        return self.registry.get(name)

    def get_help(self, command_name: Optional[str] = None) -> str:
        """Get help text.

        Args:
            command_name: Specific command to get help for

        Returns:
            Help text
        """
        if command_name:
            command = self.registry.get(command_name)
            if command:
                return command.get_help()
            return f"Unknown command: {command_name}"

        return self.registry.get_help_text()

    def get_completions(self, partial: str) -> List[str]:
        """Get command completions for partial input.

        Args:
            partial: Partial command text

        Returns:
            List of possible completions
        """
        if not partial.startswith('/'):
            return []

        partial_cmd = partial[1:]
        matches = self.registry.get_commands_by_prefix(partial_cmd)
        return ['/' + cmd for cmd in matches]

    def add_to_history(self, command: str):
        """Add command to history.

        Args:
            command: Command to add
        """
        self.history.append(command)
        if len(self.history) > self.max_history:
            self.history.pop(0)

    def get_history(self, limit: int = 10) -> List[str]:
        """Get command history.

        Args:
            limit: Maximum number of items

        Returns:
            List of recent commands
        """
        return self.history[-limit:]

    def clear_history(self):
        """Clear command history."""
        self.history.clear()

    def load_commands_from_module(self, module_path: str) -> int:
        """Load commands from a Python module.

        Args:
            module_path: Path to module (e.g., "libs.commands.definitions.basic")

        Returns:
            Number of commands loaded
        """
        import importlib

        try:
            module = importlib.import_module(module_path)
            count = 0

            # Look for Command subclasses
            for name in dir(module):
                obj = getattr(module, name)
                if (isinstance(obj, type) and
                    issubclass(obj, Command) and
                    obj != Command):
                    # Instantiate and register
                    try:
                        command = obj()
                        if self.register_command(command):
                            count += 1
                    except:
                        pass

            # Look for register_commands function
            if hasattr(module, 'register_commands'):
                commands = module.register_commands()
                for command in commands:
                    if self.register_command(command):
                        count += 1

            return count

        except ImportError:
            return 0

    def load_commands_from_directory(self, directory: Path) -> int:
        """Load all command modules from a directory.

        Args:
            directory: Directory containing command modules

        Returns:
            Total number of commands loaded
        """
        if not directory.exists():
            return 0

        total = 0
        for py_file in directory.glob("*.py"):
            if py_file.name.startswith('_'):
                continue

            # Convert path to module name
            module_name = py_file.stem
            module_path = f"libs.commands.definitions.{module_name}"

            total += self.load_commands_from_module(module_path)

        return total

    def set_context(self, context: CommandContext):
        """Set the default command context.

        Args:
            context: Command context
        """
        self.context = context

    def update_context(self, **kwargs):
        """Update context attributes.

        Args:
            **kwargs: Attributes to update
        """
        for key, value in kwargs.items():
            setattr(self.context, key, value)