"""
Main session manager that coordinates all session components.
"""

from typing import Optional, Dict, Any, List
from pathlib import Path

from .todo_manager import TodoManager, TodoItem, TodoStatus
from .context_tracker import ContextTracker, ContextStats
from .state_manager import StateManager, SessionState


class SessionManager:
    """Manages the complete session including todos, context, and state."""

    def __init__(self, session_id: Optional[str] = None,
                 max_context_tokens: int = 192000,
                 persist_dir: Optional[Path] = None):
        """Initialize session manager.

        Args:
            session_id: Optional session ID
            max_context_tokens: Maximum context tokens (default 192K)
            persist_dir: Optional directory for persistence
        """
        # Initialize components
        self.todos = TodoManager()
        self.context = ContextTracker(max_tokens=max_context_tokens)
        self.state = StateManager(session_id=session_id, persist_dir=persist_dir)

        # Quick access to session ID
        self.session_id = self.state.state.session_id

    # --- TODO Management ---

    def add_todo(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> TodoItem:
        """Add a new TODO item.

        Args:
            content: TODO content
            metadata: Optional metadata

        Returns:
            Created TodoItem
        """
        return self.todos.add(content, metadata)

    def update_todo_status(self, todo_id: str, status: TodoStatus) -> bool:
        """Update TODO status.

        Args:
            todo_id: TODO ID
            status: New status

        Returns:
            True if updated
        """
        return self.todos.update_status(todo_id, status)

    def get_todos(self, status: Optional[TodoStatus] = None) -> List[TodoItem]:
        """Get TODO items.

        Args:
            status: Optional status filter

        Returns:
            List of TodoItems
        """
        return self.todos.get_all(status)

    def get_todo_summary(self) -> Dict[str, int]:
        """Get TODO summary by status.

        Returns:
            Dictionary of status counts
        """
        return self.todos.get_summary()

    # --- Context Management ---

    def update_context(self, messages: List[Dict[str, Any]]):
        """Update context statistics from messages.

        Args:
            messages: List of messages
        """
        self.context.update_from_messages(messages)

    def get_context_stats(self) -> ContextStats:
        """Get current context statistics.

        Returns:
            ContextStats object
        """
        return self.context.stats

    def should_compact_context(self) -> bool:
        """Check if context should be compacted.

        Returns:
            True if compaction needed
        """
        return self.context.stats.should_compact

    def get_context_status(self) -> str:
        """Get formatted context status.

        Returns:
            Formatted status string
        """
        return self.context.get_status_display()

    # --- State Management ---

    def change_directory(self, path: str) -> bool:
        """Change working directory.

        Args:
            path: New directory path

        Returns:
            True if successful
        """
        return self.state.change_directory(path)

    def get_working_directory(self) -> str:
        """Get current working directory.

        Returns:
            Working directory path
        """
        return self.state.state.working_directory

    def record_tool_call(self, tool_name: str, params: Dict[str, Any],
                        result: Any, success: bool = True, error: Optional[str] = None):
        """Record a tool call.

        Args:
            tool_name: Tool name
            params: Tool parameters
            result: Tool result
            success: Whether successful
            error: Error message if failed
        """
        self.state.add_tool_call(tool_name, params, result, success, error)

    def set_exit_on_error(self, enabled: bool):
        """Set exit-on-error mode.

        Args:
            enabled: Whether to enable
        """
        self.state.set_flag('exit_on_error', enabled)

    def get_exit_on_error(self) -> bool:
        """Get exit-on-error mode.

        Returns:
            True if enabled
        """
        return self.state.state.exit_on_error

    def set_debug_mode(self, enabled: bool):
        """Set debug mode.

        Args:
            enabled: Whether to enable
        """
        self.state.set_flag('debug_mode', enabled)

    def get_tool_summary(self) -> Dict[str, int]:
        """Get tool usage summary.

        Returns:
            Dictionary of tool call counts
        """
        return self.state.get_tool_summary()

    # --- Session Operations ---

    def clear(self, clear_todos: bool = True, clear_context: bool = True,
              clear_tool_history: bool = True):
        """Clear session data.

        Args:
            clear_todos: Clear TODO list
            clear_context: Clear context stats
            clear_tool_history: Clear tool call history
        """
        if clear_todos:
            self.todos.clear()

        if clear_context:
            self.context.reset()

        if clear_tool_history:
            self.state.state.tool_call_history.clear()
            self.state.state.tool_call_count = 0
            self.state.state.last_tool_error = None

    def get_summary(self) -> Dict[str, Any]:
        """Get complete session summary.

        Returns:
            Dictionary with session information
        """
        return {
            'session_id': self.session_id,
            'working_directory': self.get_working_directory(),
            'todos': self.get_todo_summary(),
            'context': self.context.stats.to_dict(),
            'tools': {
                'total_calls': self.state.state.tool_call_count,
                'last_error': self.state.state.last_tool_error,
                'summary': self.get_tool_summary()
            },
            'flags': {
                'exit_on_error': self.state.state.exit_on_error,
                'debug_mode': self.state.state.debug_mode
            }
        }

    def save_session(self, filename: Optional[str] = None):
        """Save session to file.

        Args:
            filename: Optional filename
        """
        # Save state
        self.state.save(filename)

        # Save todos separately if needed
        if self.state.persist_dir:
            todo_file = f"{self.session_id}_todos.json"
            todo_path = self.state.persist_dir / todo_file
            import json
            with open(todo_path, 'w') as f:
                json.dump(self.todos.to_list(), f, indent=2)

    def load_session(self, filename: str) -> bool:
        """Load session from file.

        Args:
            filename: Filename to load

        Returns:
            True if loaded successfully
        """
        # Load state
        if not self.state.load(filename):
            return False

        # Update session ID
        self.session_id = self.state.state.session_id

        # Load todos if available
        if self.state.persist_dir:
            todo_file = f"{self.session_id}_todos.json"
            todo_path = self.state.persist_dir / todo_file
            if todo_path.exists():
                import json
                with open(todo_path, 'r') as f:
                    todos = json.load(f)
                self.todos.from_list(todos)

        return True