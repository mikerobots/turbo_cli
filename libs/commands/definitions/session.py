"""
Session-related commands for CLI applications.
"""

from typing import List, TYPE_CHECKING
from datetime import datetime

from ..base import Command, CommandResult, CommandStatus

if TYPE_CHECKING:
    from ..base import CommandContext
    from libs.session import TodoStatus


class TodosCommand(Command):
    """Show and manage TODO list."""

    def __init__(self):
        super().__init__(
            name="todos",
            description="Show current TODO list",
            aliases=["todo", "tasks"]
        )
        self.usage = "[add|complete|cancel] [text/id]"
        self.examples = [
            "/todos - Show all TODOs",
            "/todos add Fix the bug - Add a new TODO",
            "/todos complete 1 - Mark TODO #1 as complete",
            "/todos cancel 2 - Cancel TODO #2"
        ]

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute todos command."""
        if not context.session:
            return CommandResult(
                CommandStatus.ERROR,
                message="Session management not available"
            )

        if not args:
            # Show TODOs
            todos = context.session.get_todos()
            if not todos:
                message = "No active TODOs. Use /todos add <text> to create one."
            else:
                from libs.session import TodoStatus

                message = "📋 Active TODOs:\n"
                for i, todo in enumerate(todos, 1):
                    if todo.status == TodoStatus.COMPLETED:
                        symbol = "✓"
                    elif todo.status == TodoStatus.IN_PROGRESS:
                        symbol = "⚡"
                    elif todo.status == TodoStatus.CANCELLED:
                        symbol = "✗"
                    else:
                        symbol = "○"

                    message += f"  {i:2d}. {symbol} {todo.content}\n"

                # Add summary
                summary = context.session.get_todo_summary()
                message += f"\n📊 Summary: "
                message += f"{summary.get('pending', 0)} pending, "
                message += f"{summary.get('in_progress', 0)} in progress, "
                message += f"{summary.get('completed', 0)} completed"

            context.add_message("TODOs", message, "info")
            return CommandResult(CommandStatus.SUCCESS)

        # Handle subcommands
        action = args[0].lower()

        if action == "add" and len(args) > 1:
            # Add new TODO
            text = " ".join(args[1:])
            todo = context.session.add_todo(text)
            message = f"✅ Added TODO: {todo.content}"
            context.add_message("System", message, "success")
            return CommandResult(CommandStatus.SUCCESS, message=message)

        elif action in ["complete", "done"] and len(args) > 1:
            # Complete TODO
            try:
                index = int(args[1]) - 1
                todos = context.session.get_todos()
                if 0 <= index < len(todos):
                    from libs.session import TodoStatus
                    todo = todos[index]
                    context.session.update_todo_status(todo.id, TodoStatus.COMPLETED)
                    message = f"✓ Completed: {todo.content}"
                    context.add_message("System", message, "success")
                    return CommandResult(CommandStatus.SUCCESS, message=message)
                else:
                    return CommandResult(
                        CommandStatus.ERROR,
                        message=f"Invalid TODO number: {args[1]}"
                    )
            except ValueError:
                return CommandResult(
                    CommandStatus.ERROR,
                    message=f"Invalid TODO number: {args[1]}"
                )

        elif action == "cancel" and len(args) > 1:
            # Cancel TODO
            try:
                index = int(args[1]) - 1
                todos = context.session.get_todos()
                if 0 <= index < len(todos):
                    from libs.session import TodoStatus
                    todo = todos[index]
                    context.session.update_todo_status(todo.id, TodoStatus.CANCELLED)
                    message = f"✗ Cancelled: {todo.content}"
                    context.add_message("System", message, "warning")
                    return CommandResult(CommandStatus.SUCCESS, message=message)
                else:
                    return CommandResult(
                        CommandStatus.ERROR,
                        message=f"Invalid TODO number: {args[1]}"
                    )
            except ValueError:
                return CommandResult(
                    CommandStatus.ERROR,
                    message=f"Invalid TODO number: {args[1]}"
                )

        else:
            return CommandResult(
                CommandStatus.ERROR,
                message="Usage: /todos [add|complete|cancel] [text/number]"
            )


class ContextCommand(Command):
    """Show context usage statistics."""

    def __init__(self):
        super().__init__(
            name="context",
            description="Show context usage statistics",
            aliases=["ctx", "usage"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute context command."""
        if not context.session:
            return CommandResult(
                CommandStatus.ERROR,
                message="Session management not available"
            )

        # Update context from conversation if available
        if context.conversation:
            context.session.update_context(context.conversation.get_all_messages())

        stats = context.session.get_context_stats()

        info = f"""📊 Context Statistics:
━━━━━━━━━━━━━━━━━━━━━
  Usage: {stats.usage_percentage:.1f}% of {stats.max_tokens//1000}K tokens
  Messages: {stats.message_count}
  Tokens: ~{stats.total_tokens:,}
  Characters: {stats.total_characters:,}

⚠️  Thresholds:
  Warning at: {stats.warning_threshold//1000}K tokens ({(stats.warning_threshold/stats.max_tokens)*100:.0f}%)
  Auto-compact: {stats.should_compact}

📈 Status: {context.session.get_context_status()}"""

        color = "warning" if stats.usage_percentage > 75 else "info"
        context.add_message("Context", info, color)

        return CommandResult(CommandStatus.SUCCESS, data=stats.to_dict())


class ToolsCommand(Command):
    """Show tool usage statistics."""

    def __init__(self):
        super().__init__(
            name="tools",
            description="Show tool usage statistics",
            aliases=["tool"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute tools command."""
        if not context.session:
            return CommandResult(
                CommandStatus.ERROR,
                message="Session management not available"
            )

        tool_summary = context.session.get_tool_summary()
        state = context.session.state.state

        info = f"""🛠️  Tool Usage Statistics:
━━━━━━━━━━━━━━━━━━━━━━
  Total Calls: {state.tool_call_count}
  Last Error: {state.last_tool_error or 'None'}

📊 Usage by Tool:"""

        if tool_summary:
            for tool_name, count in sorted(tool_summary.items(), key=lambda x: x[1], reverse=True):
                info += f"\n  • {tool_name}: {count} call{'s' if count != 1 else ''}"
        else:
            info += "\n  No tool calls yet"

        # Show recent tool calls if any
        if state.tool_call_history:
            info += "\n\n📜 Recent Calls (last 5):"
            for record in state.tool_call_history[-5:]:
                timestamp = datetime.fromisoformat(record['timestamp']).strftime('%H:%M:%S')
                status = "✓" if record['success'] else "✗"
                info += f"\n  {status} [{timestamp}] {record['tool']}"
                if record.get('error'):
                    info += f" - Error: {record['error'][:50]}"

        context.add_message("Tools", info, "info")
        return CommandResult(CommandStatus.SUCCESS, data=tool_summary)


class SessionCommand(Command):
    """Show session information and summary."""

    def __init__(self):
        super().__init__(
            name="session",
            description="Show session information",
            aliases=["info", "status"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute session command."""
        if not context.session:
            return CommandResult(
                CommandStatus.ERROR,
                message="Session management not available"
            )

        summary = context.session.get_summary()

        info = f"""📊 Session Information:
━━━━━━━━━━━━━━━━━━━━━━
🆔 Session ID: {summary['session_id']}
📁 Working Directory: {summary['working_directory']}

📋 TODOs:
  • Pending: {summary['todos'].get('pending', 0)}
  • In Progress: {summary['todos'].get('in_progress', 0)}
  • Completed: {summary['todos'].get('completed', 0)}

💾 Context:
  • Usage: {summary['context']['usage_percentage']:.1f}%
  • Tokens: ~{summary['context']['total_tokens']:,}
  • Should Compact: {summary['context']['should_compact']}

🛠️  Tools:
  • Total Calls: {summary['tools']['total_calls']}
  • Last Error: {summary['tools']['last_error'] or 'None'}

⚙️  Settings:
  • Exit on Error: {summary['flags']['exit_on_error']}
  • Debug Mode: {summary['flags']['debug_mode']}"""

        context.add_message("Session", info, "info")
        return CommandResult(CommandStatus.SUCCESS, data=summary)


class LogsCommand(Command):
    """Show log file locations."""

    def __init__(self):
        super().__init__(
            name="logs",
            description="Show log file locations",
            aliases=["log"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute logs command."""
        from pathlib import Path

        # Find logs directory
        logs_dir = Path.cwd() / "logs"
        if not logs_dir.exists():
            # Try parent directory
            logs_dir = Path(__file__).parent.parent.parent.parent / "logs"

        if logs_dir.exists():
            info = f"""📄 Log Files Location:
━━━━━━━━━━━━━━━━━━━━━
📁 Directory: {logs_dir}

Available Logs:"""

            for log_file in sorted(logs_dir.glob("*.log")):
                size = log_file.stat().st_size
                if size > 1024 * 1024:
                    size_str = f"{size / (1024 * 1024):.1f} MB"
                elif size > 1024:
                    size_str = f"{size / 1024:.1f} KB"
                else:
                    size_str = f"{size} B"

                info += f"\n  • {log_file.name} ({size_str})"

            # Also check for text logs
            for txt_file in sorted(logs_dir.glob("*.txt")):
                size = txt_file.stat().st_size
                if size > 1024 * 1024:
                    size_str = f"{size / (1024 * 1024):.1f} MB"
                elif size > 1024:
                    size_str = f"{size / 1024:.1f} KB"
                else:
                    size_str = f"{size} B"

                info += f"\n  • {txt_file.name} ({size_str})"

        else:
            info = "No logs directory found."

        context.add_message("System", info, "info")
        return CommandResult(CommandStatus.SUCCESS)


def register_commands():
    """Register all session commands.

    Returns:
        List of Command instances
    """
    return [
        TodosCommand(),
        ContextCommand(),
        ToolsCommand(),
        SessionCommand(),
        LogsCommand(),
    ]