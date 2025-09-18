"""
Base command class and result types.
"""

from typing import Any, Dict, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod


class CommandStatus(Enum):
    """Status of command execution."""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    CANCELLED = "cancelled"


@dataclass
class CommandResult:
    """Result from command execution."""
    status: CommandStatus
    message: Optional[str] = None
    data: Any = None
    needs_redraw: bool = True
    error: Optional[Exception] = None

    @property
    def success(self) -> bool:
        """Check if command succeeded."""
        return self.status == CommandStatus.SUCCESS

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'status': self.status.value,
            'message': self.message,
            'data': self.data,
            'error': str(self.error) if self.error else None
        }


class Command(ABC):
    """Abstract base class for commands."""

    def __init__(self, name: str, description: str = "",
                 aliases: Optional[List[str]] = None,
                 hidden: bool = False):
        """Initialize command.

        Args:
            name: Primary command name
            description: Command description for help
            aliases: Alternative names for the command
            hidden: Whether to hide from help listing
        """
        self.name = name
        self.description = description
        self.aliases = aliases or []
        self.hidden = hidden
        self.usage = ""
        self.examples: List[str] = []

    @abstractmethod
    def execute(self, args: List[str], context: Any) -> CommandResult:
        """Execute the command.

        Args:
            args: Command arguments
            context: Command context with access to app state

        Returns:
            CommandResult with execution outcome
        """
        pass

    def validate_args(self, args: List[str]) -> Optional[str]:
        """Validate command arguments.

        Args:
            args: Arguments to validate

        Returns:
            Error message if validation fails, None if valid
        """
        return None

    def get_help(self) -> str:
        """Get detailed help for this command.

        Returns:
            Help text for the command
        """
        help_text = f"{self.name}"
        if self.aliases:
            help_text += f" (aliases: {', '.join(self.aliases)})"
        help_text += f"\n  {self.description}"

        if self.usage:
            help_text += f"\n  Usage: /{self.name} {self.usage}"

        if self.examples:
            help_text += "\n  Examples:"
            for example in self.examples:
                help_text += f"\n    {example}"

        return help_text

    def get_completion_suggestions(self, partial: str) -> List[str]:
        """Get completion suggestions for partial input.

        Args:
            partial: Partial argument text

        Returns:
            List of suggestions
        """
        return []


class FunctionCommand(Command):
    """Command that wraps a function."""

    def __init__(self, name: str, func: Callable, description: str = "",
                 aliases: Optional[List[str]] = None, hidden: bool = False):
        """Initialize function-based command.

        Args:
            name: Command name
            func: Function to execute
            description: Command description
            aliases: Alternative names
            hidden: Whether to hide from help
        """
        super().__init__(name, description, aliases, hidden)
        self.func = func

        # Extract docstring for help if no description
        if not description and func.__doc__:
            self.description = func.__doc__.strip().split('\n')[0]

    def execute(self, args: List[str], context: Any) -> CommandResult:
        """Execute the wrapped function.

        Args:
            args: Command arguments
            context: Command context

        Returns:
            CommandResult from function execution
        """
        try:
            # Call function with args and context
            result = self.func(args, context)

            # Handle different return types
            if isinstance(result, CommandResult):
                return result
            elif isinstance(result, str):
                return CommandResult(CommandStatus.SUCCESS, message=result)
            elif result is None:
                return CommandResult(CommandStatus.SUCCESS)
            else:
                return CommandResult(CommandStatus.SUCCESS, data=result)

        except Exception as e:
            return CommandResult(CommandStatus.ERROR,
                               message=f"Command failed: {str(e)}",
                               error=e)


class AsyncCommand(Command):
    """Command that executes asynchronously."""

    @abstractmethod
    async def execute_async(self, args: List[str], context: Any) -> CommandResult:
        """Execute the command asynchronously.

        Args:
            args: Command arguments
            context: Command context

        Returns:
            CommandResult with execution outcome
        """
        pass

    def execute(self, args: List[str], context: Any) -> CommandResult:
        """Synchronous wrapper for async execution.

        Args:
            args: Command arguments
            context: Command context

        Returns:
            CommandResult (may indicate async execution started)
        """
        # This would typically schedule the async execution
        # and return immediately
        return CommandResult(
            CommandStatus.INFO,
            message=f"Command '{self.name}' scheduled for async execution"
        )