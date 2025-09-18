"""
Basic built-in commands for CLI applications.
"""

from typing import List, TYPE_CHECKING
import os
from datetime import datetime

from ..base import Command, CommandResult, CommandStatus

if TYPE_CHECKING:
    from ..base import CommandContext


class ClearCommand(Command):
    """Clear conversation and context."""

    def __init__(self):
        super().__init__(
            name="clear",
            description="Clear conversation history and context",
            aliases=["cls", "reset"]
        )
        self.usage = "[all|conversation|todos|context]"
        self.examples = [
            "/clear - Clear conversation only",
            "/clear all - Clear everything",
            "/clear todos - Clear TODO list only"
        ]

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute clear command."""
        what = args[0] if args else "conversation"

        if what == "all":
            # Clear everything
            if context.conversation:
                context.conversation.clear_conversation()
            if context.session:
                context.session.clear(clear_todos=True, clear_context=True, clear_tool_history=True)
            if context.ui and hasattr(context.ui, 'messages'):
                context.ui.messages.messages.clear()

            message = "✨ All history and context cleared. Starting fresh!"

        elif what == "conversation":
            # Clear conversation only
            if context.conversation:
                context.conversation.clear_conversation()
            if context.session:
                context.session.clear(clear_todos=False, clear_context=True, clear_tool_history=False)
            if context.ui and hasattr(context.ui, 'messages'):
                context.ui.messages.messages.clear()

            message = "💬 Conversation history cleared."

        elif what == "todos":
            # Clear TODOs only
            if context.session:
                context.session.todos.clear()
            message = "📋 TODO list cleared."

        elif what == "context":
            # Reset context tracking only
            if context.session:
                context.session.context.reset()
            message = "📊 Context statistics reset."

        else:
            return CommandResult(
                CommandStatus.ERROR,
                message=f"Unknown clear target: {what}. Use: all, conversation, todos, or context"
            )

        context.add_message("System", message, "success")
        return CommandResult(CommandStatus.SUCCESS, message=message)


class HelpCommand(Command):
    """Show help information."""

    def __init__(self):
        super().__init__(
            name="help",
            description="Show help and available commands",
            aliases=["h", "?", "commands"]
        )
        self.usage = "[command_name]"
        self.examples = [
            "/help - Show all commands",
            "/help clear - Show help for clear command"
        ]

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute help command."""
        from ..api import get_command_manager

        manager = get_command_manager()
        if not manager:
            return CommandResult(
                CommandStatus.ERROR,
                message="Command manager not available"
            )

        if args:
            # Help for specific command
            help_text = manager.get_help(args[0])
        else:
            # General help
            help_text = """📚 Command Help
================

Type /command to execute a command.
Type /help <command> for detailed help on a specific command.

""" + manager.get_help()

            # Add keyboard shortcuts
            help_text += """

⌨️  Keyboard Shortcuts:
  Ctrl+Enter - Send message
  Enter      - New line (multiline)
  ESC        - Interrupt streaming
  Ctrl+C     - Exit application
  Ctrl+U     - Clear current line
  Ctrl+W     - Delete word backward"""

        context.add_message("Help", help_text, "info")
        return CommandResult(CommandStatus.SUCCESS)


class PwdCommand(Command):
    """Show current working directory."""

    def __init__(self):
        super().__init__(
            name="pwd",
            description="Show current working directory",
            aliases=["cwd"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute pwd command."""
        working_dir = context.get_working_directory()

        # Add some context info
        info = f"""📁 Current Directory: {working_dir}

📊 Directory Info:
  Date: {datetime.now().strftime('%A, %B %d, %Y')}
  Time: {datetime.now().strftime('%I:%M %p')}"""

        try:
            # Count files in directory
            items = os.listdir(working_dir)
            files = sum(1 for i in items if os.path.isfile(os.path.join(working_dir, i)))
            dirs = sum(1 for i in items if os.path.isdir(os.path.join(working_dir, i)))
            info += f"\n  Contents: {files} files, {dirs} directories"
        except:
            pass

        context.add_message("System", info, "info")
        return CommandResult(CommandStatus.SUCCESS, data=working_dir)


class CdCommand(Command):
    """Change working directory."""

    def __init__(self):
        super().__init__(
            name="cd",
            description="Change working directory",
            aliases=["chdir"]
        )
        self.usage = "[path]"
        self.examples = [
            "/cd ~ - Go to home directory",
            "/cd .. - Go up one directory",
            "/cd /tmp - Go to /tmp"
        ]

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute cd command."""
        if not args:
            # No args = go to home
            target_dir = os.path.expanduser("~")
        else:
            # Join args in case path has spaces
            target_dir = " ".join(args)
            target_dir = os.path.expanduser(target_dir)

        # Try to change directory
        if context.set_working_directory(target_dir):
            new_dir = context.get_working_directory()

            # Update tools manager if available
            if context.tools_manager:
                context.tools_manager.root_dir = new_dir

            message = f"📁 Changed directory to: {new_dir}"
            context.add_message("System", message, "success")
            return CommandResult(CommandStatus.SUCCESS, message=message, data=new_dir)
        else:
            message = f"❌ Failed to change directory: {target_dir}"
            context.add_message("System", message, "error")
            return CommandResult(CommandStatus.ERROR, message=message)


class ExitCommand(Command):
    """Exit the application."""

    def __init__(self):
        super().__init__(
            name="exit",
            description="Exit the application",
            aliases=["quit", "q", "bye"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute exit command."""
        # Call exit callback if available
        if context.on_exit:
            context.on_exit()
        else:
            # Set app state to trigger exit
            context.set_app_state('running', False)

        return CommandResult(
            CommandStatus.SUCCESS,
            message="Goodbye! 👋"
        )


class HistoryCommand(Command):
    """Show command history."""

    def __init__(self):
        super().__init__(
            name="history",
            description="Show command history",
            aliases=["hist"]
        )
        self.usage = "[limit]"
        self.examples = [
            "/history - Show last 10 commands",
            "/history 20 - Show last 20 commands"
        ]

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute history command."""
        from ..api import get_command_manager

        manager = get_command_manager()
        if not manager:
            return CommandResult(
                CommandStatus.ERROR,
                message="Command manager not available"
            )

        limit = 10
        if args:
            try:
                limit = int(args[0])
            except ValueError:
                pass

        history = manager.get_history(limit)
        if not history:
            message = "No command history available."
        else:
            message = "📜 Command History:\n"
            for i, cmd in enumerate(history, 1):
                message += f"  {i:2d}. {cmd}\n"

        context.add_message("System", message.strip(), "info")
        return CommandResult(CommandStatus.SUCCESS)


def register_commands():
    """Register all basic commands.

    Returns:
        List of Command instances
    """
    return [
        ClearCommand(),
        HelpCommand(),
        PwdCommand(),
        CdCommand(),
        ExitCommand(),
        HistoryCommand(),
    ]