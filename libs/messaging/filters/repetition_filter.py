"""
Repetition Detection Filter

Detects and prevents repetitive patterns in LLM responses.
"""

import re
from typing import Dict, Any, Optional, Tuple


class RepetitionFilter:
    """Filter to detect and handle repetitive patterns in messages."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the repetition filter.

        Args:
            config: Configuration dictionary with options:
                - max_consecutive_repeats: Maximum allowed consecutive character repeats (default: 50)
                - max_phrase_repeats: Maximum times a phrase can repeat (default: 5)
                - min_phrase_length: Minimum length for phrase detection (default: 10)
        """
        config = config or {}
        self.max_consecutive_repeats = config.get('max_consecutive_repeats', 50)
        self.max_phrase_repeats = config.get('max_phrase_repeats', 5)
        self.min_phrase_length = config.get('min_phrase_length', 10)

    def check_repetition(self, text: str) -> Tuple[bool, Optional[str]]:
        """
        Check for repetitive patterns in text.

        Args:
            text: Text to check

        Returns:
            Tuple of (has_repetition, description)
        """
        # Check for consecutive character repetition
        char_repeat_pattern = r'(.)\1{' + str(self.max_consecutive_repeats) + ',}'
        char_match = re.search(char_repeat_pattern, text)
        if char_match:
            return True, f"Excessive character repetition detected: '{char_match.group(0)[:20]}...'"

        # Check for repeated phrases
        if len(text) >= self.min_phrase_length * 2:
            # Look for repeated sequences
            for length in range(self.min_phrase_length, min(100, len(text) // 2)):
                for start in range(len(text) - length * 2):
                    phrase = text[start:start + length]
                    # Count occurrences of this phrase
                    count = text.count(phrase)
                    if count > self.max_phrase_repeats:
                        # Check if it's actually repeating consecutively
                        repeated_pattern = phrase * self.max_phrase_repeats
                        if repeated_pattern in text:
                            return True, f"Phrase repetition detected: '{phrase[:50]}...' repeated {count} times"

        # Check for line repetition
        lines = text.split('\n')
        if len(lines) > 3:
            # Check for repeated lines
            line_counts = {}
            for line in lines:
                stripped = line.strip()
                if len(stripped) > 5:  # Ignore very short lines
                    line_counts[stripped] = line_counts.get(stripped, 0) + 1

            for line, count in line_counts.items():
                if count > self.max_phrase_repeats:
                    return True, f"Line repetition detected: '{line[:50]}...' repeated {count} times"

            # Check for repeated multi-line blocks
            for block_size in range(2, min(10, len(lines) // 2)):
                for i in range(len(lines) - block_size * 2):
                    block = '\n'.join(lines[i:i + block_size])
                    if len(block) > 20:  # Meaningful block size
                        # Count occurrences
                        count = 0
                        for j in range(i, len(lines) - block_size + 1):
                            test_block = '\n'.join(lines[j:j + block_size])
                            if test_block == block:
                                count += 1
                        if count >= 3:  # Found 3+ repetitions of a block
                            return True, f"Block repetition detected: {block_size} lines repeated {count} times"

        return False, None

    def filter(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Filter a message for repetition.

        Args:
            message: Message dictionary with 'content' field

        Returns:
            Filtered message (may be truncated or marked)
        """
        content = message.get('content', '')

        has_repetition, description = self.check_repetition(content)

        if has_repetition:
            # Find where the repetition starts and truncate
            truncated = self._truncate_at_repetition(content)

            # Add warning to the message
            warning = f"\n\n[⚠️ Response truncated due to repetition: {description}]"

            message['content'] = truncated + warning
            message['repetition_detected'] = True
            message['repetition_description'] = description

        return message

    def _truncate_at_repetition(self, text: str) -> str:
        """
        Truncate text at the point where repetition begins.

        Args:
            text: Text to truncate

        Returns:
            Truncated text
        """
        # Try to find where the repetition starts
        best_cutoff = len(text)

        # Check for character repetition
        char_repeat_pattern = r'(.)\1{10,}'  # Look for 10+ repeats to find start
        matches = list(re.finditer(char_repeat_pattern, text))
        if matches:
            best_cutoff = min(best_cutoff, matches[0].start())

        # Check for phrase repetition
        for length in range(10, min(100, len(text) // 3)):
            for start in range(len(text) - length * 3):
                phrase = text[start:start + length]
                # Check if this phrase repeats immediately
                if text[start + length:start + length * 2] == phrase:
                    if text[start + length * 2:start + length * 3] == phrase:
                        # Found triple repetition
                        best_cutoff = min(best_cutoff, start + length)
                        break

        # Truncate at a reasonable boundary if possible
        truncated = text[:best_cutoff]

        # Try to end at a sentence boundary
        last_period = truncated.rfind('.')
        last_newline = truncated.rfind('\n')

        if last_period > best_cutoff - 100:
            truncated = truncated[:last_period + 1]
        elif last_newline > best_cutoff - 100:
            truncated = truncated[:last_newline]

        return truncated


def create_filter(config: Optional[Dict[str, Any]] = None) -> RepetitionFilter:
    """
    Factory function to create a repetition filter.

    Args:
        config: Optional configuration dictionary

    Returns:
        RepetitionFilter instance
    """
    return RepetitionFilter(config)


# Module-level filter instance
default_filter = RepetitionFilter()


def check_for_repetition(text: str) -> Tuple[bool, Optional[str]]:
    """
    Convenience function to check text for repetition.

    Args:
        text: Text to check

    Returns:
        Tuple of (has_repetition, description)
    """
    return default_filter.check_repetition(text)


def filter_repetition(message: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to filter a message for repetition.

    Args:
        message: Message to filter

    Returns:
        Filtered message
    """
    return default_filter.filter(message)