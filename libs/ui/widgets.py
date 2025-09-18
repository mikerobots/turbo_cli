"""
Custom UI widgets and components for CLI applications.

Provides reusable UI elements like spinners, status displays, and formatted messages.
"""

from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime
import os


class Spinner:
    """Animated spinner for showing activity."""

    # Different spinner styles
    STYLES = {
        'dots': ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'],
        'line': ['⎯', '\\', '|', '/'],
        'circle': ['◐', '◓', '◑', '◒'],
        'braille': ['⣾', '⣽', '⣻', '⢿', '⡿', '⣟', '⣯', '⣷'],
        'arrow': ['←', '↖', '↑', '↗', '→', '↘', '↓', '↙'],
        'box': ['▖', '▘', '▝', '▗'],
        'bounce': ['⠁', '⠂', '⠄', '⡀', '⢀', '⠠', '⠐', '⠈'],
    }

    def __init__(self, style: str = 'dots'):
        """Initialize spinner with given style.

        Args:
            style: Style name from STYLES dict
        """
        self.frames = self.STYLES.get(style, self.STYLES['dots'])
        self.current_frame = 0

    def get_frame(self) -> str:
        """Get current animation frame."""
        return self.frames[self.current_frame % len(self.frames)]

    def advance(self) -> str:
        """Advance to next frame and return it."""
        frame = self.get_frame()
        self.current_frame += 1
        return frame

    def reset(self):
        """Reset spinner to first frame."""
        self.current_frame = 0


class StatusBuilder:
    """Builder for creating formatted status messages."""

    def __init__(self):
        """Initialize status builder."""
        self.parts: List[str] = []

    def add_spinner(self, spinner: Spinner) -> 'StatusBuilder':
        """Add spinner to status.

        Args:
            spinner: Spinner instance

        Returns:
            Self for chaining
        """
        self.parts.append(spinner.get_frame())
        return self

    def add_text(self, text: str) -> 'StatusBuilder':
        """Add text to status.

        Args:
            text: Text to add

        Returns:
            Self for chaining
        """
        self.parts.append(text)
        return self

    def add_separator(self, sep: str = '|') -> 'StatusBuilder':
        """Add separator to status.

        Args:
            sep: Separator string

        Returns:
            Self for chaining
        """
        self.parts.append(sep)
        return self

    def add_percentage(self, value: float, label: str = '', decimals: int = 1) -> 'StatusBuilder':
        """Add percentage display to status.

        Args:
            value: Percentage value (0-100)
            label: Optional label
            decimals: Number of decimal places

        Returns:
            Self for chaining
        """
        fmt = f"{{:.{decimals}f}}%"
        pct_str = fmt.format(value)
        if label:
            self.parts.append(f"{label}: {pct_str}")
        else:
            self.parts.append(pct_str)
        return self

    def add_counter(self, current: int, total: Optional[int] = None, label: str = '') -> 'StatusBuilder':
        """Add counter display to status.

        Args:
            current: Current value
            total: Optional total value
            label: Optional label

        Returns:
            Self for chaining
        """
        if total is not None:
            counter_str = f"{current}/{total}"
        else:
            counter_str = str(current)

        if label:
            self.parts.append(f"{label}: {counter_str}")
        else:
            self.parts.append(counter_str)
        return self

    def build(self) -> str:
        """Build the final status string.

        Returns:
            Formatted status string
        """
        return ' '.join(self.parts)


class ContextDisplay:
    """Display for context usage information."""

    def __init__(self, usage_percentage: float, total_tokens: int = 0,
                 max_tokens: int = 192000):
        """Initialize context display.

        Args:
            usage_percentage: Current usage percentage
            total_tokens: Total tokens used
            max_tokens: Maximum allowed tokens
        """
        self.usage_percentage = usage_percentage
        self.total_tokens = total_tokens
        self.max_tokens = max_tokens
        self.is_streaming = False

    def get_status(self) -> Tuple[str, str]:
        """Get formatted status and color.

        Returns:
            Tuple of (status_text, color_name)
        """
        # Format token display
        if self.total_tokens > 0:
            if self.total_tokens >= 1000:
                tokens_display = f"~{self.total_tokens:,} tokens"
            else:
                tokens_display = f"{self.total_tokens} tokens"
        else:
            tokens_display = ""

        # Format context display
        context_display = f"{self.usage_percentage:.1f}% context"

        # Determine status based on usage
        if self.usage_percentage > 90:
            icon = "⚠️"
            color = "warning"
        elif self.usage_percentage > 75:
            icon = "⚡"
            color = "success"  # Green even at high usage when ready
        else:
            icon = "✓"
            color = "success"

        # Build status parts
        parts = [icon, context_display]
        if tokens_display:
            parts.append(tokens_display)
        parts.append("Ready")

        status = " | ".join(parts)
        return status, color

    def get_streaming_status(self, spinner: Spinner) -> Tuple[str, str]:
        """Get status for streaming mode.

        Args:
            spinner: Spinner instance for animation

        Returns:
            Tuple of (status_text, color_name)
        """
        context_display = f"{self.usage_percentage:.1f}% context"
        # Use get_frame() since the spinner is advanced elsewhere
        status = f"{spinner.get_frame()} Streaming | {context_display} | ESC to interrupt"
        return status, "info"  # Blue color for streaming

    def get_completion_status(self) -> Tuple[str, str]:
        """Get status for when streaming just completed.

        Returns:
            Tuple of (status_text, color_name) with green color
        """
        # Format token display
        if self.total_tokens > 0:
            if self.total_tokens >= 1000:
                tokens_display = f"~{self.total_tokens:,} tokens"
            else:
                tokens_display = f"{self.total_tokens} tokens"
        else:
            tokens_display = ""

        context_display = f"{self.usage_percentage:.1f}% context"

        # Build status with checkmark
        parts = ["✓ Complete", context_display]
        if tokens_display:
            parts.append(tokens_display)

        status = " | ".join(parts)
        return status, "success"  # Always green for completion

    def set_streaming(self, is_streaming: bool):
        """Set the streaming state explicitly.

        Args:
            is_streaming: True if streaming is active, False otherwise
        """
        self.is_streaming = is_streaming

    def get_current_status(self, spinner: Optional['Spinner'] = None) -> Tuple[str, str]:
        """Get status based on current streaming state.

        Args:
            spinner: Optional spinner for streaming animation

        Returns:
            Tuple of (status_text, color_name)
        """
        if self.is_streaming and spinner:
            # Blue while streaming
            return self.get_streaming_status(spinner)
        else:
            # Green when done/waiting (not streaming)
            return self.get_status()


class WelcomeMessage:
    """Formatted welcome message builder."""

    def __init__(self, app_name: str = "CLI Application"):
        """Initialize welcome message.

        Args:
            app_name: Name of the application
        """
        self.app_name = app_name
        self.sections: List[Tuple[str, List[str]]] = []

    def add_info(self, label: str, value: str) -> 'WelcomeMessage':
        """Add info line.

        Args:
            label: Info label
            value: Info value

        Returns:
            Self for chaining
        """
        self.sections.append(('info', [(label, value)]))
        return self

    def add_section(self, title: str, items: List[str]) -> 'WelcomeMessage':
        """Add a section with items.

        Args:
            title: Section title
            items: List of items

        Returns:
            Self for chaining
        """
        self.sections.append(('section', (title, items)))
        return self

    def add_separator(self) -> 'WelcomeMessage':
        """Add separator line.

        Returns:
            Self for chaining
        """
        self.sections.append(('separator', None))
        return self

    def build(self) -> str:
        """Build formatted welcome message.

        Returns:
            Formatted message string
        """
        lines = [f"🚀 Welcome to {self.app_name}"]
        lines.append("━" * 30)

        for section_type, data in self.sections:
            if section_type == 'info':
                for label, value in data:
                    lines.append(f"{label}: {value}")
            elif section_type == 'section':
                title, items = data
                lines.append(f"\n{title}:")
                for item in items:
                    lines.append(f"  • {item}")
            elif section_type == 'separator':
                lines.append("━" * 30)

        return '\n'.join(lines)


class ProgressIndicator:
    """Progress indicator for long operations."""

    def __init__(self, total: Optional[int] = None, show_percentage: bool = True,
                 show_bar: bool = True, bar_width: int = 20):
        """Initialize progress indicator.

        Args:
            total: Total number of items
            show_percentage: Whether to show percentage
            show_bar: Whether to show progress bar
            bar_width: Width of progress bar
        """
        self.total = total
        self.current = 0
        self.show_percentage = show_percentage
        self.show_bar = show_bar
        self.bar_width = bar_width

    def update(self, current: int):
        """Update current progress.

        Args:
            current: Current progress value
        """
        self.current = current

    def increment(self, amount: int = 1):
        """Increment progress.

        Args:
            amount: Amount to increment by
        """
        self.current += amount

    def get_display(self) -> str:
        """Get formatted progress display.

        Returns:
            Formatted progress string
        """
        parts = []

        if self.total:
            percentage = (self.current / self.total) * 100

            if self.show_bar:
                filled = int((self.current / self.total) * self.bar_width)
                empty = self.bar_width - filled
                bar = '█' * filled + '░' * empty
                parts.append(f"[{bar}]")

            if self.show_percentage:
                parts.append(f"{percentage:.1f}%")

            parts.append(f"{self.current}/{self.total}")
        else:
            # Indeterminate progress
            parts.append(f"Progress: {self.current}")

        return ' '.join(parts)


class SymbolSets:
    """Common symbol sets for UI elements."""

    # Status symbols
    SUCCESS = "✓"
    ERROR = "✗"
    WARNING = "⚠️"
    INFO = "ℹ️"
    PENDING = "○"
    IN_PROGRESS = "⚡"
    COMPLETED = "✓"
    CANCELLED = "✗"

    # Navigation symbols
    ARROW_RIGHT = "→"
    ARROW_LEFT = "←"
    ARROW_UP = "↑"
    ARROW_DOWN = "↓"

    # Bullet points
    BULLET = "•"
    TRIANGLE = "▶"
    CIRCLE = "○"
    SQUARE = "■"

    # Box drawing
    HORIZONTAL = "─"
    VERTICAL = "│"
    TOP_LEFT = "┌"
    TOP_RIGHT = "┐"
    BOTTOM_LEFT = "└"
    BOTTOM_RIGHT = "┘"

    # Emoji indicators
    ROCKET = "🚀"
    TOOLS = "🛠️"
    CLIPBOARD = "📋"
    FOLDER = "📁"
    CALENDAR = "📅"
    CLOCK = "🕐"
    SETTINGS = "⚙️"
    STOP = "🛑"


class FormatUtils:
    """Utility functions for formatting text."""

    @staticmethod
    def truncate(text: str, max_length: int, suffix: str = "...") -> str:
        """Truncate text to maximum length.

        Args:
            text: Text to truncate
            max_length: Maximum length
            suffix: Suffix to add when truncated

        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text
        return text[:max_length - len(suffix)] + suffix

    @staticmethod
    def format_size(bytes_size: int) -> str:
        """Format byte size as human readable.

        Args:
            bytes_size: Size in bytes

        Returns:
            Formatted size string
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_size < 1024.0:
                if unit == 'B':
                    return f"{bytes_size} {unit}"
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f} PB"

    @staticmethod
    def format_duration(seconds: float) -> str:
        """Format duration as human readable.

        Args:
            seconds: Duration in seconds

        Returns:
            Formatted duration string
        """
        if seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        else:
            hours = int(seconds / 3600)
            minutes = int((seconds % 3600) / 60)
            return f"{hours}h {minutes}m"

    @staticmethod
    def format_timestamp(dt: Optional[datetime] = None,
                        include_date: bool = True,
                        include_time: bool = True) -> str:
        """Format datetime as readable string.

        Args:
            dt: Datetime object (uses now if None)
            include_date: Include date part
            include_time: Include time part

        Returns:
            Formatted timestamp
        """
        if dt is None:
            dt = datetime.now()

        parts = []
        if include_date:
            parts.append(dt.strftime("%Y-%m-%d"))
        if include_time:
            parts.append(dt.strftime("%H:%M:%S"))

        return ' '.join(parts)


# Export main classes
__all__ = [
    'Spinner',
    'StatusBuilder',
    'ContextDisplay',
    'WelcomeMessage',
    'ProgressIndicator',
    'SymbolSets',
    'FormatUtils',
]