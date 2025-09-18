"""
Command execution context.
"""

from typing import Any, Dict, Optional, Callable, TYPE_CHECKING
from dataclasses import dataclass, field

if TYPE_CHECKING:
    from libs.session import SessionManager
    from libs.messaging import ConversationManager


@dataclass
class CommandContext:
    """Context passed to commands during execution.

    Provides access to application state and services.
    """

    # Core components
    ui: Any = None  # UI controller
    session: Optional['SessionManager'] = None
    conversation: Optional['ConversationManager'] = None
    config: Dict[str, Any] = field(default_factory=dict)

    # Tools and services
    tools_manager: Any = None
    llm_endpoint: Any = None

    # Callbacks
    on_message: Optional[Callable[[str, str, str], None]] = None  # (sender, text, color)
    on_redraw: Optional[Callable[[], None]] = None
    on_exit: Optional[Callable[[], None]] = None

    # Application state
    app_state: Dict[str, Any] = field(default_factory=dict)

    def add_message(self, sender: str, text: str, color: str = "default"):
        """Add a message to the UI.

        Args:
            sender: Message sender
            text: Message text
            color: Color name
        """
        if self.on_message:
            self.on_message(sender, text, color)
        elif self.ui and hasattr(self.ui, 'add_message'):
            self.ui.add_message(sender, text, color)
            if hasattr(self.ui, 'messages') and hasattr(self.ui.messages, 'scroll_to_bottom'):
                self.ui.messages.scroll_to_bottom()

    def redraw(self):
        """Request UI redraw."""
        if self.on_redraw:
            self.on_redraw()
        elif hasattr(self, 'draw_all'):
            self.draw_all()

    def get_working_directory(self) -> str:
        """Get current working directory.

        Returns:
            Working directory path
        """
        if self.session:
            return self.session.get_working_directory()
        import os
        return os.getcwd()

    def set_working_directory(self, path: str) -> bool:
        """Change working directory.

        Args:
            path: New directory path

        Returns:
            True if successful
        """
        if self.session:
            return self.session.change_directory(path)

        import os
        try:
            os.chdir(path)
            return True
        except:
            return False

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value.

        Args:
            key: Config key
            default: Default value

        Returns:
            Config value or default
        """
        return self.config.get(key, default)

    def set_app_state(self, key: str, value: Any):
        """Set application state value.

        Args:
            key: State key
            value: State value
        """
        self.app_state[key] = value

    def get_app_state(self, key: str, default: Any = None) -> Any:
        """Get application state value.

        Args:
            key: State key
            default: Default value

        Returns:
            State value or default
        """
        return self.app_state.get(key, default)