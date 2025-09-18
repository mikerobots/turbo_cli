"""
Command registry for storing and looking up commands.
"""

from typing import Dict, List, Optional, Set
from .command import Command


class CommandRegistry:
    """Registry for storing and retrieving commands."""

    def __init__(self):
        """Initialize command registry."""
        self.commands: Dict[str, Command] = {}
        self.aliases: Dict[str, str] = {}  # alias -> command name

    def register(self, command: Command) -> bool:
        """Register a command.

        Args:
            command: Command to register

        Returns:
            True if registered, False if name already exists
        """
        # Check if name is already registered
        if command.name in self.commands or command.name in self.aliases:
            return False

        # Register the command
        self.commands[command.name] = command

        # Register aliases
        for alias in command.aliases:
            if alias not in self.commands and alias not in self.aliases:
                self.aliases[alias] = command.name

        return True

    def unregister(self, name: str) -> bool:
        """Unregister a command.

        Args:
            name: Command name to unregister

        Returns:
            True if unregistered, False if not found
        """
        if name in self.commands:
            command = self.commands[name]

            # Remove aliases
            for alias in command.aliases:
                self.aliases.pop(alias, None)

            # Remove command
            del self.commands[name]
            return True

        return False

    def get(self, name: str) -> Optional[Command]:
        """Get a command by name or alias.

        Args:
            name: Command name or alias

        Returns:
            Command if found, None otherwise
        """
        # Direct lookup
        if name in self.commands:
            return self.commands[name]

        # Alias lookup
        if name in self.aliases:
            actual_name = self.aliases[name]
            return self.commands.get(actual_name)

        return None

    def exists(self, name: str) -> bool:
        """Check if a command exists.

        Args:
            name: Command name or alias

        Returns:
            True if exists
        """
        return name in self.commands or name in self.aliases

    def list_commands(self, include_hidden: bool = False) -> List[str]:
        """List all registered command names.

        Args:
            include_hidden: Whether to include hidden commands

        Returns:
            List of command names
        """
        if include_hidden:
            return sorted(self.commands.keys())

        return sorted([
            name for name, cmd in self.commands.items()
            if not cmd.hidden
        ])

    def list_all_names(self, include_hidden: bool = False) -> Set[str]:
        """List all command names and aliases.

        Args:
            include_hidden: Whether to include hidden commands

        Returns:
            Set of all names and aliases
        """
        names = set()

        for name, cmd in self.commands.items():
            if include_hidden or not cmd.hidden:
                names.add(name)
                names.update(cmd.aliases)

        return names

    def get_commands_by_prefix(self, prefix: str,
                               include_hidden: bool = False) -> List[str]:
        """Get commands that start with a prefix.

        Args:
            prefix: Prefix to search for
            include_hidden: Whether to include hidden commands

        Returns:
            List of matching command names
        """
        matches = []

        for name in self.list_all_names(include_hidden):
            if name.startswith(prefix):
                # Get actual command name (not alias)
                if name in self.aliases:
                    name = self.aliases[name]
                if name not in matches:
                    matches.append(name)

        return sorted(matches)

    def clear(self):
        """Clear all registered commands."""
        self.commands.clear()
        self.aliases.clear()

    def get_help_text(self, include_hidden: bool = False) -> str:
        """Get formatted help text for all commands.

        Args:
            include_hidden: Whether to include hidden commands

        Returns:
            Formatted help text
        """
        lines = ["Available Commands:"]

        for name in self.list_commands(include_hidden):
            cmd = self.commands[name]
            line = f"  /{name}"

            if cmd.aliases:
                line += f" (or: {', '.join(['/' + a for a in cmd.aliases])})"

            line += f" - {cmd.description}"
            lines.append(line)

        return "\n".join(lines)