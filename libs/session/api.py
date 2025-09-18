"""
Session Management API

High-level API for session state management in CLI applications.

Example Usage:
    from libs.session import create_session, TodoStatus

    # Create a session
    session = create_session()

    # Add TODOs
    todo = session.add_todo("Implement feature X")
    session.update_todo_status(todo.id, TodoStatus.IN_PROGRESS)

    # Track context usage
    session.update_context(messages)
    if session.should_compact_context():
        # Compact messages
        pass

    # Record tool calls
    session.record_tool_call("file_read", {"path": "test.txt"}, "content", success=True)

    # Get session summary
    summary = session.get_summary()
"""

from typing import Optional, Dict, Any, List
from pathlib import Path

from .base import (
    SessionManager,
    SessionState,
    TodoManager,
    TodoItem,
    TodoStatus,
    ContextTracker,
    ContextStats,
    StateManager
)

# Global default session instance
_default_session: Optional[SessionManager] = None


def create_session(session_id: Optional[str] = None,
                  max_context_tokens: int = 192000,
                  persist_dir: Optional[str] = None,
                  exit_on_error: bool = False,
                  debug_mode: bool = False) -> SessionManager:
    """Create a new session manager.

    Args:
        session_id: Optional session ID (auto-generated if not provided)
        max_context_tokens: Maximum context tokens (default 192K)
        persist_dir: Optional directory for persistence
        exit_on_error: Enable exit-on-error mode
        debug_mode: Enable debug mode

    Returns:
        Configured SessionManager instance

    Example:
        session = create_session(
            max_context_tokens=100000,
            persist_dir="~/.cli_sessions",
            exit_on_error=True
        )
    """
    persist_path = Path(persist_dir).expanduser() if persist_dir else None

    session = SessionManager(
        session_id=session_id,
        max_context_tokens=max_context_tokens,
        persist_dir=persist_path
    )

    # Set initial flags
    if exit_on_error:
        session.set_exit_on_error(True)
    if debug_mode:
        session.set_debug_mode(True)

    return session


def get_default_session() -> SessionManager:
    """Get or create the default session.

    Returns:
        The default SessionManager instance

    Example:
        session = get_default_session()
        session.add_todo("Complete task")
    """
    global _default_session
    if _default_session is None:
        _default_session = create_session()
    return _default_session


def set_default_session(session: SessionManager):
    """Set the default session.

    Args:
        session: SessionManager to set as default

    Example:
        custom_session = create_session(persist_dir="~/.my_sessions")
        set_default_session(custom_session)
    """
    global _default_session
    _default_session = session


def reset_default_session():
    """Reset the default session to None.

    Example:
        reset_default_session()
        # Next call to get_default_session() will create a new one
    """
    global _default_session
    _default_session = None


class SessionBuilder:
    """Builder pattern for creating customized sessions.

    Provides a fluent interface for configuring sessions.

    Example:
        session = SessionBuilder() \
            .with_id("my_session") \
            .with_max_tokens(100000) \
            .with_persistence("~/.sessions") \
            .with_exit_on_error() \
            .build()
    """

    def __init__(self):
        """Initialize session builder."""
        self._session_id = None
        self._max_tokens = 192000
        self._persist_dir = None
        self._exit_on_error = False
        self._debug_mode = False
        self._initial_todos = []
        self._metadata = {}

    def with_id(self, session_id: str) -> 'SessionBuilder':
        """Set session ID.

        Args:
            session_id: Session identifier

        Returns:
            Self for chaining
        """
        self._session_id = session_id
        return self

    def with_max_tokens(self, max_tokens: int) -> 'SessionBuilder':
        """Set maximum context tokens.

        Args:
            max_tokens: Maximum tokens

        Returns:
            Self for chaining
        """
        self._max_tokens = max_tokens
        return self

    def with_persistence(self, directory: str) -> 'SessionBuilder':
        """Enable persistence to directory.

        Args:
            directory: Directory path for persistence

        Returns:
            Self for chaining
        """
        self._persist_dir = directory
        return self

    def with_exit_on_error(self) -> 'SessionBuilder':
        """Enable exit-on-error mode.

        Returns:
            Self for chaining
        """
        self._exit_on_error = True
        return self

    def with_debug_mode(self) -> 'SessionBuilder':
        """Enable debug mode.

        Returns:
            Self for chaining
        """
        self._debug_mode = True
        return self

    def with_todo(self, content: str) -> 'SessionBuilder':
        """Add an initial TODO.

        Args:
            content: TODO content

        Returns:
            Self for chaining
        """
        self._initial_todos.append(content)
        return self

    def with_metadata(self, key: str, value: Any) -> 'SessionBuilder':
        """Add metadata.

        Args:
            key: Metadata key
            value: Metadata value

        Returns:
            Self for chaining
        """
        self._metadata[key] = value
        return self

    def build(self) -> SessionManager:
        """Build and return the configured session.

        Returns:
            Configured SessionManager
        """
        session = create_session(
            session_id=self._session_id,
            max_context_tokens=self._max_tokens,
            persist_dir=self._persist_dir,
            exit_on_error=self._exit_on_error,
            debug_mode=self._debug_mode
        )

        # Add initial todos
        for todo_content in self._initial_todos:
            session.add_todo(todo_content)

        # Add metadata
        for key, value in self._metadata.items():
            session.state.set_metadata(key, value)

        return session


# Convenience functions

def quick_session(name: str = None) -> SessionManager:
    """Create a quick session with common defaults.

    Args:
        name: Optional session name

    Returns:
        SessionManager with sensible defaults

    Example:
        session = quick_session("analysis")
    """
    builder = SessionBuilder()
    if name:
        builder = builder.with_id(name)
    return builder \
        .with_max_tokens(150000) \
        .with_exit_on_error() \
        .build()


def load_session(filepath: str, persist_dir: str = None) -> Optional[SessionManager]:
    """Load a session from file.

    Args:
        filepath: Path to session file
        persist_dir: Directory containing session files

    Returns:
        Loaded SessionManager or None if failed

    Example:
        session = load_session("session_20240315.json", "~/.sessions")
    """
    persist_path = Path(persist_dir).expanduser() if persist_dir else Path.cwd()

    session = SessionManager(persist_dir=persist_path)
    if session.load_session(filepath):
        return session
    return None


# Export main classes and functions
__all__ = [
    # Main classes
    'SessionManager',
    'SessionState',
    'SessionBuilder',

    # Components
    'TodoItem',
    'TodoStatus',
    'ContextStats',

    # Factory functions
    'create_session',
    'get_default_session',
    'set_default_session',
    'reset_default_session',
    'quick_session',
    'load_session',

    # Re-exported from base
    'TodoManager',
    'ContextTracker',
    'StateManager',
]