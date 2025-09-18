"""
Command Framework API

High-level API for command management in CLI applications.

Example Usage:
    from libs.commands import get_command_manager, register_command

    # Get the command manager
    manager = get_command_manager()

    # Register a function as command
    @register_command("greet", description="Greet the user")
    def greet_command(args, context):
        name = args[0] if args else "World"
        return f"Hello, {name}!"

    # Execute command
    result = manager.execute("/greet Alice")
"""

from typing import Optional, List, Callable, Any
from pathlib import Path

from .base import (
    Command,
    CommandResult,
    CommandStatus,
    CommandManager,
    CommandContext,
    CommandRegistry,
    FunctionCommand,
)

# Global command manager instance
_global_manager: Optional[CommandManager] = None


def get_command_manager(create_if_none: bool = True) -> Optional[CommandManager]:
    """Get the global command manager.

    Args:
        create_if_none: Create a new manager if none exists

    Returns:
        CommandManager instance or None

    Example:
        manager = get_command_manager()
        manager.execute("/help")
    """
    global _global_manager
    if _global_manager is None and create_if_none:
        _global_manager = CommandManager()
        # Load built-in commands
        _global_manager.load_commands_from_directory(
            Path(__file__).parent / "definitions"
        )
    return _global_manager


def create_command_manager(context: Optional[CommandContext] = None) -> CommandManager:
    """Create a new command manager.

    Args:
        context: Initial command context

    Returns:
        New CommandManager instance

    Example:
        from libs.commands import create_command_manager, CommandContext

        context = CommandContext(
            ui=my_ui,
            session=my_session
        )
        manager = create_command_manager(context)
    """
    manager = CommandManager(context)
    # Load built-in commands
    manager.load_commands_from_directory(
        Path(__file__).parent / "definitions"
    )
    return manager


def set_global_manager(manager: CommandManager):
    """Set the global command manager.

    Args:
        manager: CommandManager to set as global

    Example:
        manager = create_command_manager()
        set_global_manager(manager)
    """
    global _global_manager
    _global_manager = manager


def register_command(name: str = None, description: str = "",
                    aliases: Optional[List[str]] = None,
                    manager: Optional[CommandManager] = None):
    """Decorator to register a function as a command.

    Args:
        name: Command name (uses function name if not provided)
        description: Command description
        aliases: Alternative names
        manager: CommandManager to register with (uses global if not provided)

    Returns:
        Decorator function

    Example:
        @register_command("hello", description="Say hello", aliases=["hi"])
        def hello_command(args, context):
            return "Hello!"
    """
    def decorator(func: Callable):
        cmd_name = name or func.__name__.replace('_command', '').replace('_', '-')
        cmd_desc = description or func.__doc__ or ""

        # Get manager
        mgr = manager or get_command_manager()
        if mgr:
            command = FunctionCommand(cmd_name, func, cmd_desc, aliases)
            mgr.register_command(command)

        return func

    return decorator


def execute_command(command_line: str, context: Optional[CommandContext] = None,
                   manager: Optional[CommandManager] = None) -> CommandResult:
    """Execute a command line.

    Args:
        command_line: Full command line (e.g., "/help")
        context: Command context
        manager: CommandManager to use (uses global if not provided)

    Returns:
        CommandResult from execution

    Example:
        result = execute_command("/help")
        if result.success:
            print(result.message)
    """
    mgr = manager or get_command_manager()
    if not mgr:
        return CommandResult(
            CommandStatus.ERROR,
            message="No command manager available"
        )
    return mgr.execute(command_line, context)


def list_commands(include_hidden: bool = False,
                  manager: Optional[CommandManager] = None) -> List[str]:
    """List available commands.

    Args:
        include_hidden: Whether to include hidden commands
        manager: CommandManager to use (uses global if not provided)

    Returns:
        List of command names

    Example:
        commands = list_commands()
        for cmd in commands:
            print(f"  /{cmd}")
    """
    mgr = manager or get_command_manager()
    if not mgr:
        return []
    return mgr.list_commands(include_hidden)


def get_command_help(command_name: Optional[str] = None,
                    manager: Optional[CommandManager] = None) -> str:
    """Get help text for commands.

    Args:
        command_name: Specific command to get help for (all if None)
        manager: CommandManager to use (uses global if not provided)

    Returns:
        Help text

    Example:
        help_text = get_command_help("clear")
        print(help_text)
    """
    mgr = manager or get_command_manager()
    if not mgr:
        return "No command manager available"
    return mgr.get_help(command_name)


def get_completions(partial: str,
                   manager: Optional[CommandManager] = None) -> List[str]:
    """Get command completions for partial input.

    Args:
        partial: Partial command text
        manager: CommandManager to use (uses global if not provided)

    Returns:
        List of possible completions

    Example:
        completions = get_completions("/he")
        # Returns: ["/help", "/hello"]
    """
    mgr = manager or get_command_manager()
    if not mgr:
        return []
    return mgr.get_completions(partial)


class CommandBuilder:
    """Builder pattern for creating commands.

    Example:
        command = CommandBuilder("status") \
            .with_description("Show system status") \
            .with_aliases(["st", "stat"]) \
            .with_usage("[component]") \
            .with_example("/status memory") \
            .with_handler(status_handler) \
            .build()
    """

    def __init__(self, name: str):
        """Initialize command builder.

        Args:
            name: Command name
        """
        self.name = name
        self.description = ""
        self.aliases: List[str] = []
        self.hidden = False
        self.usage = ""
        self.examples: List[str] = []
        self.handler: Optional[Callable] = None

    def with_description(self, description: str) -> 'CommandBuilder':
        """Set command description.

        Args:
            description: Command description

        Returns:
            Self for chaining
        """
        self.description = description
        return self

    def with_aliases(self, aliases: List[str]) -> 'CommandBuilder':
        """Set command aliases.

        Args:
            aliases: List of aliases

        Returns:
            Self for chaining
        """
        self.aliases = aliases
        return self

    def with_usage(self, usage: str) -> 'CommandBuilder':
        """Set usage pattern.

        Args:
            usage: Usage pattern

        Returns:
            Self for chaining
        """
        self.usage = usage
        return self

    def with_example(self, example: str) -> 'CommandBuilder':
        """Add an example.

        Args:
            example: Example usage

        Returns:
            Self for chaining
        """
        self.examples.append(example)
        return self

    def with_handler(self, handler: Callable) -> 'CommandBuilder':
        """Set command handler function.

        Args:
            handler: Handler function

        Returns:
            Self for chaining
        """
        self.handler = handler
        return self

    def hidden(self, is_hidden: bool = True) -> 'CommandBuilder':
        """Set hidden status.

        Args:
            is_hidden: Whether command is hidden

        Returns:
            Self for chaining
        """
        self.hidden = is_hidden
        return self

    def build(self) -> Command:
        """Build the command.

        Returns:
            Built Command instance
        """
        if not self.handler:
            raise ValueError("Command handler is required")

        command = FunctionCommand(
            self.name,
            self.handler,
            self.description,
            self.aliases,
            self.hidden
        )
        command.usage = self.usage
        command.examples = self.examples

        return command


# Export main classes and functions
__all__ = [
    # Main classes
    'Command',
    'CommandResult',
    'CommandStatus',
    'CommandManager',
    'CommandContext',
    'CommandBuilder',

    # Factory functions
    'get_command_manager',
    'create_command_manager',
    'set_global_manager',

    # Decorators and helpers
    'register_command',
    'execute_command',
    'list_commands',
    'get_command_help',
    'get_completions',

    # Re-exported from base
    'FunctionCommand',
    'CommandRegistry',
]