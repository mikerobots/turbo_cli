"""
Session Management Library

Manages application session state including:
- TODO list tracking
- Working directory management
- Tool call history
- Context usage statistics
- Application state persistence
"""

from .api import (
    SessionManager,
    SessionState,
    SessionBuilder,
    TodoItem,
    TodoStatus,
    ContextStats,
    create_session,
    get_default_session,
    set_default_session,
    reset_default_session,
    quick_session,
    load_session,
)

__all__ = [
    'SessionManager',
    'SessionState',
    'SessionBuilder',
    'TodoItem',
    'TodoStatus',
    'ContextStats',
    'create_session',
    'get_default_session',
    'set_default_session',
    'reset_default_session',
    'quick_session',
    'load_session',
]