"""
Context usage tracking for LLM conversations.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ContextStats:
    """Statistics about context usage."""
    total_tokens: int = 0
    total_characters: int = 0
    message_count: int = 0
    max_tokens: int = 192000  # Default to 192K
    max_characters: int = 768000  # Approx 4 chars per token
    warning_threshold: int = 150000  # Warn at 150K tokens
    last_updated: datetime = field(default_factory=datetime.now)

    @property
    def usage_percentage(self) -> float:
        """Calculate context usage as a percentage."""
        if self.max_tokens > 0:
            return (self.total_tokens / self.max_tokens) * 100
        return 0.0

    @property
    def character_usage_percentage(self) -> float:
        """Calculate character usage as a percentage."""
        if self.max_characters > 0:
            return (self.total_characters / self.max_characters) * 100
        return 0.0

    @property
    def should_compact(self) -> bool:
        """Check if context should be compacted."""
        return self.usage_percentage > 80

    @property
    def should_warn(self) -> bool:
        """Check if we should warn about high context usage."""
        return self.total_tokens > self.warning_threshold

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'total_tokens': self.total_tokens,
            'total_characters': self.total_characters,
            'message_count': self.message_count,
            'max_tokens': self.max_tokens,
            'max_characters': self.max_characters,
            'warning_threshold': self.warning_threshold,
            'usage_percentage': self.usage_percentage,
            'should_compact': self.should_compact,
            'should_warn': self.should_warn,
            'last_updated': self.last_updated.isoformat()
        }


class ContextTracker:
    """Tracks context usage and provides management utilities."""

    def __init__(self, max_tokens: int = 192000, chars_per_token: float = 4.0):
        """Initialize context tracker.

        Args:
            max_tokens: Maximum context tokens
            chars_per_token: Average characters per token (default 4)
        """
        self.stats = ContextStats(
            max_tokens=max_tokens,
            max_characters=int(max_tokens * chars_per_token),
            warning_threshold=int(max_tokens * 0.78)  # Warn at 78%
        )
        self.chars_per_token = chars_per_token
        self.message_sizes: List[int] = []

    def update_from_messages(self, messages: List[Dict[str, Any]]):
        """Update context statistics from messages.

        Args:
            messages: List of message dictionaries
        """
        import json

        total_chars = 0
        self.message_sizes.clear()

        for msg in messages:
            msg_str = json.dumps(msg)
            msg_size = len(msg_str)
            total_chars += msg_size
            self.message_sizes.append(msg_size)

        self.stats.total_characters = total_chars
        self.stats.total_tokens = int(total_chars / self.chars_per_token)
        self.stats.message_count = len(messages)
        self.stats.last_updated = datetime.now()

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text.

        Args:
            text: Text to estimate tokens for

        Returns:
            Estimated token count
        """
        return int(len(text) / self.chars_per_token)

    def can_add_message(self, message: Dict[str, Any]) -> bool:
        """Check if a message can be added without exceeding limits.

        Args:
            message: Message to check

        Returns:
            True if message can be added
        """
        import json
        msg_chars = len(json.dumps(message))
        msg_tokens = self.estimate_tokens(json.dumps(message))

        return (self.stats.total_tokens + msg_tokens) < self.stats.max_tokens

    def get_compaction_candidates(self, target_reduction: float = 0.3) -> List[int]:
        """Get indices of messages that could be removed for compaction.

        Args:
            target_reduction: Target reduction ratio (0.3 = reduce by 30%)

        Returns:
            List of message indices to remove
        """
        if not self.message_sizes:
            return []

        # Calculate target size
        target_chars = int(self.stats.total_characters * (1 - target_reduction))

        # Keep recent messages, remove older ones
        candidates = []
        removed_chars = 0

        # Start from oldest messages (excluding system prompt at index 0)
        for i in range(1, len(self.message_sizes) - 10):  # Keep last 10 messages
            if removed_chars >= (self.stats.total_characters - target_chars):
                break
            candidates.append(i)
            removed_chars += self.message_sizes[i]

        return candidates

    def get_status_display(self) -> str:
        """Get a formatted status display string.

        Returns:
            Formatted status string
        """
        usage = self.stats.usage_percentage
        tokens = self.stats.total_tokens

        if usage > 90:
            icon = "⚠️"
            status = "critical"
        elif usage > 75:
            icon = "⚡"
            status = "high"
        else:
            icon = "✓"
            status = "normal"

        return f"{icon} {usage:.1f}% context | ~{tokens:,} tokens | {status}"

    def reset(self):
        """Reset context tracking statistics."""
        self.stats.total_tokens = 0
        self.stats.total_characters = 0
        self.stats.message_count = 0
        self.stats.last_updated = datetime.now()
        self.message_sizes.clear()