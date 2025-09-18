"""
TODO list management for session tracking.
"""

from typing import List, Dict, Any, Optional
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime


class TodoStatus(Enum):
    """Status of a TODO item."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass
class TodoItem:
    """Represents a single TODO item."""
    id: str
    content: str
    status: TodoStatus = TodoStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'id': self.id,
            'content': self.content,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TodoItem':
        """Create from dictionary."""
        return cls(
            id=data['id'],
            content=data['content'],
            status=TodoStatus(data['status']),
            created_at=datetime.fromisoformat(data['created_at']),
            updated_at=datetime.fromisoformat(data['updated_at']),
            metadata=data.get('metadata', {})
        )


class TodoManager:
    """Manages TODO items for the session."""

    def __init__(self):
        """Initialize TODO manager."""
        self.todos: Dict[str, TodoItem] = {}
        self._id_counter = 0

    def add(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> TodoItem:
        """Add a new TODO item.

        Args:
            content: The TODO content/description
            metadata: Optional metadata for the TODO

        Returns:
            The created TodoItem
        """
        self._id_counter += 1
        todo_id = f"todo_{self._id_counter}"
        todo = TodoItem(
            id=todo_id,
            content=content,
            metadata=metadata or {}
        )
        self.todos[todo_id] = todo
        return todo

    def update_status(self, todo_id: str, status: TodoStatus) -> bool:
        """Update the status of a TODO item.

        Args:
            todo_id: The ID of the TODO to update
            status: The new status

        Returns:
            True if updated, False if TODO not found
        """
        if todo_id in self.todos:
            self.todos[todo_id].status = status
            self.todos[todo_id].updated_at = datetime.now()
            return True
        return False

    def get(self, todo_id: str) -> Optional[TodoItem]:
        """Get a TODO item by ID.

        Args:
            todo_id: The ID of the TODO

        Returns:
            The TodoItem if found, None otherwise
        """
        return self.todos.get(todo_id)

    def get_all(self, status: Optional[TodoStatus] = None) -> List[TodoItem]:
        """Get all TODO items, optionally filtered by status.

        Args:
            status: Optional status filter

        Returns:
            List of TodoItems
        """
        todos = list(self.todos.values())
        if status:
            todos = [t for t in todos if t.status == status]
        return sorted(todos, key=lambda t: t.created_at, reverse=True)

    def clear(self, status: Optional[TodoStatus] = None):
        """Clear TODO items.

        Args:
            status: If provided, only clear TODOs with this status
        """
        if status:
            self.todos = {
                tid: todo for tid, todo in self.todos.items()
                if todo.status != status
            }
        else:
            self.todos.clear()
            self._id_counter = 0

    def get_summary(self) -> Dict[str, int]:
        """Get a summary of TODO counts by status.

        Returns:
            Dictionary mapping status to count
        """
        summary = {status.value: 0 for status in TodoStatus}
        for todo in self.todos.values():
            summary[todo.status.value] += 1
        return summary

    def to_list(self) -> List[Dict[str, Any]]:
        """Convert all TODOs to a list of dictionaries.

        Returns:
            List of TODO dictionaries
        """
        return [todo.to_dict() for todo in self.get_all()]

    def from_list(self, todos: List[Dict[str, Any]]):
        """Load TODOs from a list of dictionaries.

        Args:
            todos: List of TODO dictionaries
        """
        self.todos.clear()
        for todo_data in todos:
            todo = TodoItem.from_dict(todo_data)
            self.todos[todo.id] = todo
            # Update ID counter
            try:
                todo_num = int(todo.id.split('_')[1])
                self._id_counter = max(self._id_counter, todo_num)
            except (IndexError, ValueError):
                pass