"""
Session state management.
"""

import os
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class SessionState:
    """Complete session state."""
    session_id: str
    working_directory: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Tool execution history
    tool_call_history: List[Dict[str, Any]] = field(default_factory=list)
    tool_call_count: int = 0
    last_tool_error: Optional[str] = None

    # Session flags
    exit_on_error: bool = False
    debug_mode: bool = False

    # Custom metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'session_id': self.session_id,
            'working_directory': self.working_directory,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'tool_call_history': self.tool_call_history,
            'tool_call_count': self.tool_call_count,
            'last_tool_error': self.last_tool_error,
            'exit_on_error': self.exit_on_error,
            'debug_mode': self.debug_mode,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SessionState':
        """Create from dictionary."""
        return cls(
            session_id=data['session_id'],
            working_directory=data['working_directory'],
            created_at=datetime.fromisoformat(data['created_at']),
            updated_at=datetime.fromisoformat(data['updated_at']),
            tool_call_history=data.get('tool_call_history', []),
            tool_call_count=data.get('tool_call_count', 0),
            last_tool_error=data.get('last_tool_error'),
            exit_on_error=data.get('exit_on_error', False),
            debug_mode=data.get('debug_mode', False),
            metadata=data.get('metadata', {})
        )


class StateManager:
    """Manages session state and persistence."""

    def __init__(self, session_id: Optional[str] = None, persist_dir: Optional[Path] = None):
        """Initialize state manager.

        Args:
            session_id: Optional session ID (generated if not provided)
            persist_dir: Optional directory for persistence
        """
        if session_id is None:
            session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.state = SessionState(
            session_id=session_id,
            working_directory=os.getcwd()
        )

        self.persist_dir = persist_dir
        if persist_dir:
            persist_dir.mkdir(parents=True, exist_ok=True)

    def change_directory(self, new_dir: str) -> bool:
        """Change the working directory.

        Args:
            new_dir: New directory path

        Returns:
            True if successful, False otherwise
        """
        try:
            expanded = os.path.expanduser(new_dir)
            if os.path.isdir(expanded):
                os.chdir(expanded)
                self.state.working_directory = os.getcwd()
                self.state.updated_at = datetime.now()
                return True
        except Exception:
            pass
        return False

    def add_tool_call(self, tool_name: str, params: Dict[str, Any],
                      result: Any, success: bool = True, error: Optional[str] = None):
        """Record a tool call execution.

        Args:
            tool_name: Name of the tool
            params: Parameters passed to the tool
            result: Result from the tool
            success: Whether the call succeeded
            error: Error message if failed
        """
        tool_record = {
            'timestamp': datetime.now().isoformat(),
            'tool': tool_name,
            'params': params,
            'success': success,
            'error': error
        }

        # Don't store large results
        if result and len(str(result)) < 1000:
            tool_record['result'] = result

        self.state.tool_call_history.append(tool_record)
        self.state.tool_call_count += 1

        if error:
            self.state.last_tool_error = error

        self.state.updated_at = datetime.now()

        # Keep history size manageable
        if len(self.state.tool_call_history) > 100:
            self.state.tool_call_history = self.state.tool_call_history[-100:]

    def set_flag(self, flag_name: str, value: bool):
        """Set a session flag.

        Args:
            flag_name: Name of the flag
            value: Flag value
        """
        if hasattr(self.state, flag_name):
            setattr(self.state, flag_name, value)
            self.state.updated_at = datetime.now()

    def set_metadata(self, key: str, value: Any):
        """Set metadata value.

        Args:
            key: Metadata key
            value: Metadata value
        """
        self.state.metadata[key] = value
        self.state.updated_at = datetime.now()

    def get_metadata(self, key: str, default: Any = None) -> Any:
        """Get metadata value.

        Args:
            key: Metadata key
            default: Default value if key not found

        Returns:
            Metadata value or default
        """
        return self.state.metadata.get(key, default)

    def save(self, filename: Optional[str] = None):
        """Save session state to file.

        Args:
            filename: Optional filename (uses session_id if not provided)
        """
        if not self.persist_dir:
            return

        if filename is None:
            filename = f"{self.state.session_id}.json"

        filepath = self.persist_dir / filename
        with open(filepath, 'w') as f:
            json.dump(self.state.to_dict(), f, indent=2)

    def load(self, filename: str) -> bool:
        """Load session state from file.

        Args:
            filename: Filename to load from

        Returns:
            True if loaded successfully
        """
        if not self.persist_dir:
            return False

        filepath = self.persist_dir / filename
        if not filepath.exists():
            return False

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            self.state = SessionState.from_dict(data)
            return True
        except Exception:
            return False

    def get_tool_summary(self) -> Dict[str, int]:
        """Get summary of tool usage.

        Returns:
            Dictionary mapping tool names to call counts
        """
        summary = {}
        for record in self.state.tool_call_history:
            tool = record['tool']
            summary[tool] = summary.get(tool, 0) + 1
        return summary