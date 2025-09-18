#!/usr/bin/env python3
"""
Simple UI Components - Reusable, testable UI building blocks.
Each component is self-contained and can be used independently.
"""

import curses
from typing import List, Optional, Tuple, Callable, Any, Dict
from dataclasses import dataclass
from enum import Enum


class Alignment(Enum):
    """Text alignment options."""
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


@dataclass
class Color:
    """Color configuration."""
    pair_id: int
    fg: int
    bg: int


class Component:
    """Base class for all UI components."""

    def __init__(self, window: Any):
        """Initialize component with a curses window."""
        self.window = window
        self.visible = True

    def draw(self):
        """Draw the component. Must be implemented by subclasses."""
        raise NotImplementedError

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input. Returns True if key was handled."""
        return False

    def clear(self):
        """Clear the component's window."""
        if self.window:
            self.window.clear()

    def refresh(self):
        """Refresh the component's window."""
        if self.window:
            self.window.refresh()


class TextDisplay(Component):
    """Scrollable text display component."""

    def __init__(self, window: Any):
        """Initialize text display."""
        super().__init__(window)
        self.lines: List[Tuple[str, Optional[int]]] = []  # (text, color_pair)
        self.scroll_pos = 0
        self.auto_scroll = True

    def add_line(self, text: str, color_pair: Optional[int] = None):
        """Add a line of text with optional color."""
        self.lines.append((text, color_pair))
        if self.auto_scroll:
            self.scroll_to_bottom()

    def add_lines(self, lines: List[str], color_pair: Optional[int] = None):
        """Add multiple lines."""
        for line in lines:
            self.add_line(line, color_pair)

    def scroll_to_bottom(self):
        """Scroll to the bottom of the text."""
        height = self.window.getmaxyx()[0]
        self.scroll_pos = max(0, len(self.lines) - height)

    def scroll_up(self, lines: int = 1):
        """Scroll up by specified lines."""
        self.scroll_pos = max(0, self.scroll_pos - lines)

    def scroll_down(self, lines: int = 1):
        """Scroll down by specified lines."""
        height = self.window.getmaxyx()[0]
        max_scroll = max(0, len(self.lines) - height)
        self.scroll_pos = min(max_scroll, self.scroll_pos + lines)

    def draw(self):
        """Draw the text display."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Get visible lines
        visible_lines = self.lines[self.scroll_pos:self.scroll_pos + height]

        for i, (text, color) in enumerate(visible_lines):
            if i < height:
                display_text = text[:width-1] if len(text) >= width else text
                try:
                    if color is not None:
                        self.window.attron(curses.color_pair(color))
                    self.window.addstr(i, 0, display_text)
                    if color is not None:
                        self.window.attroff(curses.color_pair(color))
                except curses.error:
                    pass

        self.refresh()

    def handle_key(self, key: int) -> bool:
        """Handle scrolling keys."""
        if key == curses.KEY_UP:
            self.scroll_up()
            return True
        elif key == curses.KEY_DOWN:
            self.scroll_down()
            return True
        elif key == curses.KEY_PPAGE:  # Page Up
            self.scroll_up(2)  # Scroll up by 2 lines
            return True
        elif key == curses.KEY_NPAGE:  # Page Down
            self.scroll_down(2)  # Scroll down by 2 lines
            return True
        return False


class InputField(Component):
    """Single-line input field with editing capabilities."""

    def __init__(self, window: Any, prompt: str = "> "):
        """Initialize input field."""
        super().__init__(window)
        self.prompt = prompt
        self.text = ""
        self.cursor_pos = 0
        self.history: List[str] = []
        self.history_pos = -1
        self.on_submit: Optional[Callable[[str], None]] = None

    def set_text(self, text: str):
        """Set the input text."""
        self.text = text
        self.cursor_pos = len(text)

    def clear_text(self):
        """Clear the input text."""
        self.text = ""
        self.cursor_pos = 0

    def draw(self):
        """Draw the input field."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Calculate display text
        display_text = self.prompt + self.text

        # Handle text that's too long
        if len(display_text) >= width:
            # Show the part around the cursor
            start = max(0, self.cursor_pos - (width - len(self.prompt) - 10))
            display_text = self.prompt + self.text[start:]
            cursor_x = len(self.prompt) + self.cursor_pos - start
        else:
            cursor_x = len(self.prompt) + self.cursor_pos

        # Draw text
        try:
            self.window.addstr(0, 0, display_text[:width-1])
        except curses.error:
            pass

        # Position cursor
        if cursor_x < width:
            try:
                self.window.move(0, cursor_x)
            except curses.error:
                pass

        self.refresh()

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input."""
        if key == curses.KEY_LEFT:
            if self.cursor_pos > 0:
                self.cursor_pos -= 1
            return True

        elif key == curses.KEY_RIGHT:
            if self.cursor_pos < len(self.text):
                self.cursor_pos += 1
            return True

        elif key == curses.KEY_HOME or key == 1:  # Ctrl-A
            self.cursor_pos = 0
            return True

        elif key == curses.KEY_END or key == 5:  # Ctrl-E
            self.cursor_pos = len(self.text)
            return True

        elif key == curses.KEY_BACKSPACE or key == 127:
            if self.cursor_pos > 0:
                self.text = self.text[:self.cursor_pos-1] + self.text[self.cursor_pos:]
                self.cursor_pos -= 1
            return True

        elif key == curses.KEY_DC:  # Delete key
            if self.cursor_pos < len(self.text):
                self.text = self.text[:self.cursor_pos] + self.text[self.cursor_pos+1:]
            return True

        elif key == 21:  # Ctrl-U - clear line
            self.clear_text()
            return True

        elif key == curses.KEY_UP:
            # History navigation
            if self.history and self.history_pos < len(self.history) - 1:
                self.history_pos += 1
                self.text = self.history[-(self.history_pos + 1)]
                self.cursor_pos = len(self.text)
            return True

        elif key == curses.KEY_DOWN:
            # History navigation
            if self.history_pos > -1:
                self.history_pos -= 1
                if self.history_pos == -1:
                    self.text = ""
                else:
                    self.text = self.history[-(self.history_pos + 1)]
                self.cursor_pos = len(self.text)
            return True

        elif key == ord('\n') or key == curses.KEY_ENTER or key == 10:
            # Submit
            if self.text:
                self.history.append(self.text)
                if self.on_submit:
                    self.on_submit(self.text)
                submitted_text = self.text
                self.clear_text()
                self.history_pos = -1
                return True

        elif 32 <= key <= 126:  # Printable characters
            self.text = self.text[:self.cursor_pos] + chr(key) + self.text[self.cursor_pos:]
            self.cursor_pos += 1
            return True

        return False


class MultilineInputField(Component):
    """Multiline input field with editing capabilities and paste support."""

    def __init__(self, window: Any, prompt: str = "> ", max_lines: int = 5):
        """Initialize multiline input field."""
        super().__init__(window)
        self.prompt = prompt
        self.lines: List[str] = [""]  # List of lines
        self.cursor_line = 0  # Current line
        self.cursor_col = 0  # Current column position in line
        self.scroll_offset = 0  # Vertical scroll offset
        self.h_scroll_offset = 0  # Horizontal scroll offset for long lines
        self.max_lines = max_lines  # Maximum visible lines
        self.history: List[str] = []
        self.history_pos = -1
        self.on_submit: Optional[Callable[[str], None]] = None
        self.paste_buffer = ""  # For handling multi-character paste
        self.paste_mode = False  # Track if we're in paste mode
        self.paste_timer = 0  # Time tracking for paste detection

    def get_text(self) -> str:
        """Get the complete text as a single string."""
        return "\n".join(self.lines)

    def set_text(self, text: str):
        """Set the input text, splitting into lines."""
        self.lines = text.split("\n") if text else [""]
        self.cursor_line = len(self.lines) - 1
        self.cursor_col = len(self.lines[-1])
        self._update_scroll()

    def clear_text(self):
        """Clear all input text."""
        self.lines = [""]
        self.cursor_line = 0
        self.cursor_col = 0
        self.scroll_offset = 0

    def _wrap_current_line(self):
        """Wrap the current line at word boundaries when it's too long."""
        width = self.window.getmaxyx()[1]
        prompt_len = len(self.prompt) if self.cursor_line == 0 else 0
        max_width = width - prompt_len - 1

        line = self.lines[self.cursor_line]
        if len(line) <= max_width:
            return

        # Find a good break point (prefer space, otherwise break at max_width)
        break_point = max_width
        for i in range(max_width, max(0, max_width - 20), -1):
            if i < len(line) and line[i] == ' ':
                break_point = i + 1  # Keep space on current line
                break

        # Split the line
        current_part = line[:break_point]
        next_part = line[break_point:]

        # Update current line and insert new line
        self.lines[self.cursor_line] = current_part
        self.lines.insert(self.cursor_line + 1, next_part)

        # Adjust cursor position if needed
        if self.cursor_col > break_point:
            self.cursor_line += 1
            self.cursor_col = self.cursor_col - break_point
            self._update_scroll()

    def _update_scroll(self):
        """Update scroll offset to keep cursor visible."""
        height = self.window.getmaxyx()[0]

        # Scroll up if cursor is above visible area
        if self.cursor_line < self.scroll_offset:
            self.scroll_offset = self.cursor_line

        # Scroll down if cursor is below visible area
        elif self.cursor_line >= self.scroll_offset + height:
            self.scroll_offset = self.cursor_line - height + 1

    def draw(self):
        """Draw the multiline input field."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Update horizontal scroll for current line
        if self.cursor_line < len(self.lines):
            prompt_len = len(self.prompt) if self.cursor_line == 0 else 0
            cursor_visual_pos = self.cursor_col + prompt_len

            # Scroll right if cursor is beyond visible area
            if cursor_visual_pos >= self.h_scroll_offset + width - 1:
                self.h_scroll_offset = cursor_visual_pos - width + 2

            # Scroll left if cursor is before visible area
            if cursor_visual_pos < self.h_scroll_offset:
                self.h_scroll_offset = cursor_visual_pos

        # Draw visible lines
        display_y = 0
        for line_idx in range(self.scroll_offset, min(len(self.lines), self.scroll_offset + height)):
            if display_y >= height:
                break

            # Add prompt to first line
            if line_idx == 0:
                full_text = self.prompt + self.lines[line_idx]
                prompt_len = len(self.prompt)
            else:
                full_text = self.lines[line_idx]
                prompt_len = 0

            # Apply horizontal scrolling only to the current line
            if line_idx == self.cursor_line and self.h_scroll_offset > 0:
                # Show horizontally scrolled content for current line
                if self.h_scroll_offset > 0:
                    # Add scroll indicator
                    display_text = "←" + full_text[self.h_scroll_offset + 1:]
                else:
                    display_text = full_text[self.h_scroll_offset:]

                if len(display_text) >= width:
                    display_text = display_text[:width-2] + "→"
            else:
                # Normal display for non-current lines
                display_text = full_text
                if len(display_text) >= width:
                    display_text = display_text[:width-2] + "→"

            try:
                self.window.addstr(display_y, 0, display_text[:width])
            except curses.error:
                pass

            display_y += 1

        # Position cursor
        if self.cursor_line >= self.scroll_offset and self.cursor_line < self.scroll_offset + height:
            cursor_y = self.cursor_line - self.scroll_offset

            # Calculate visual cursor position
            prompt_len = len(self.prompt) if self.cursor_line == 0 else 0
            cursor_visual_x = self.cursor_col + prompt_len - self.h_scroll_offset

            # Adjust for scroll indicator
            if self.h_scroll_offset > 0:
                cursor_visual_x += 1  # Account for "←" indicator

            # Ensure cursor stays in visible area
            cursor_visual_x = max(0, min(cursor_visual_x, width - 1))

            if cursor_visual_x < width and cursor_y < height:
                try:
                    self.window.move(cursor_y, cursor_visual_x)
                except curses.error:
                    pass

        self.refresh()

    def _insert_char(self, char: str):
        """Insert a character at the current cursor position."""
        line = self.lines[self.cursor_line]
        self.lines[self.cursor_line] = line[:self.cursor_col] + char + line[self.cursor_col:]
        self.cursor_col += 1

        # Check if we need to wrap the line
        width = self.window.getmaxyx()[1]
        prompt_len = len(self.prompt) if self.cursor_line == 0 else 0
        max_width = width - prompt_len - 1

        if len(self.lines[self.cursor_line]) > max_width:
            # Auto-wrap when line exceeds width
            self._wrap_current_line()

    def _insert_text(self, text: str, is_paste: bool = False):
        """Insert text at cursor position, handling newlines.

        Args:
            text: Text to insert
            is_paste: Whether this is a paste operation (bypasses submit detection)
        """
        if not text:
            return

        # For paste operations, temporarily disable paste mode detection
        if is_paste:
            old_paste_mode = self.paste_mode
            self.paste_mode = True

        # Split text into lines
        new_lines = text.split('\n')

        if len(new_lines) == 1:
            # Single line - just insert
            line = self.lines[self.cursor_line]
            self.lines[self.cursor_line] = line[:self.cursor_col] + text + line[self.cursor_col:]
            self.cursor_col += len(text)
        else:
            # Multiple lines - need to split and rejoin
            current_line = self.lines[self.cursor_line]
            before = current_line[:self.cursor_col]
            after = current_line[self.cursor_col:]

            # First line
            self.lines[self.cursor_line] = before + new_lines[0]

            # Middle lines
            for i in range(1, len(new_lines) - 1):
                self.lines.insert(self.cursor_line + i, new_lines[i])

            # Last line
            last_idx = self.cursor_line + len(new_lines) - 1
            self.lines.insert(last_idx, new_lines[-1] + after)

            # Update cursor
            self.cursor_line = last_idx
            self.cursor_col = len(new_lines[-1])

        # Restore paste mode if it was a paste operation
        if is_paste:
            self.paste_mode = old_paste_mode

        self._update_scroll()

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input including paste support."""
        import time

        # Detect paste mode by checking timing between keystrokes
        current_time = time.time()
        if current_time - self.paste_timer < 0.05:  # Less than 50ms between keys = likely paste
            self.paste_mode = True
        else:
            self.paste_mode = False
        self.paste_timer = current_time

        if key == curses.KEY_LEFT:
            if self.cursor_col > 0:
                self.cursor_col -= 1
            elif self.cursor_line > 0:
                self.cursor_line -= 1
                self.cursor_col = len(self.lines[self.cursor_line])
                self.h_scroll_offset = 0  # Reset horizontal scroll
                self._update_scroll()
            return True

        elif key == curses.KEY_RIGHT:
            if self.cursor_col < len(self.lines[self.cursor_line]):
                self.cursor_col += 1
            elif self.cursor_line < len(self.lines) - 1:
                self.cursor_line += 1
                self.cursor_col = 0
                self.h_scroll_offset = 0  # Reset horizontal scroll
                self._update_scroll()
            return True

        elif key == curses.KEY_UP:
            if self.cursor_line > 0:
                self.cursor_line -= 1
                self.cursor_col = min(self.cursor_col, len(self.lines[self.cursor_line]))
                self.h_scroll_offset = 0  # Reset horizontal scroll when changing lines
                self._update_scroll()
            return True

        elif key == curses.KEY_DOWN:
            if self.cursor_line < len(self.lines) - 1:
                self.cursor_line += 1
                self.cursor_col = min(self.cursor_col, len(self.lines[self.cursor_line]))
                self.h_scroll_offset = 0  # Reset horizontal scroll when changing lines
                self._update_scroll()
            return True

        elif key == curses.KEY_HOME or key == 1:  # Ctrl-A
            self.cursor_col = 0
            return True

        elif key == curses.KEY_END or key == 5:  # Ctrl-E
            self.cursor_col = len(self.lines[self.cursor_line])
            return True

        elif key == curses.KEY_BACKSPACE or key == 127:
            if self.cursor_col > 0:
                line = self.lines[self.cursor_line]
                self.lines[self.cursor_line] = line[:self.cursor_col-1] + line[self.cursor_col:]
                self.cursor_col -= 1
            elif self.cursor_line > 0:
                # Join with previous line
                prev_line = self.lines[self.cursor_line - 1]
                curr_line = self.lines[self.cursor_line]
                self.cursor_col = len(prev_line)
                self.lines[self.cursor_line - 1] = prev_line + curr_line
                del self.lines[self.cursor_line]
                self.cursor_line -= 1
                self._update_scroll()
            return True

        elif key == curses.KEY_DC:  # Delete key
            line = self.lines[self.cursor_line]
            if self.cursor_col < len(line):
                self.lines[self.cursor_line] = line[:self.cursor_col] + line[self.cursor_col+1:]
            elif self.cursor_line < len(self.lines) - 1:
                # Join with next line
                self.lines[self.cursor_line] += self.lines[self.cursor_line + 1]
                del self.lines[self.cursor_line + 1]
            return True

        elif key == 21:  # Ctrl-U - clear current line
            self.lines[self.cursor_line] = ""
            self.cursor_col = 0
            return True

        elif key == 23:  # Ctrl-W - delete word backward
            line = self.lines[self.cursor_line]
            if self.cursor_col > 0:
                # Find start of current word
                pos = self.cursor_col - 1
                while pos > 0 and line[pos] == ' ':
                    pos -= 1
                while pos > 0 and line[pos-1] != ' ':
                    pos -= 1
                self.lines[self.cursor_line] = line[:pos] + line[self.cursor_col:]
                self.cursor_col = pos
            return True

        elif key == 10 and not self.paste_mode:  # Ctrl+J - only when NOT pasting
            # Submit the message (but not during paste operations)
            text = self.get_text()
            if text.strip() and self.on_submit:
                self.history.append(text)
                self.on_submit(text)
                self.clear_text()
                self.history_pos = -1
            return True

        elif key == ord('\n') or key == 13 or (key == 10 and self.paste_mode):  # Enter or newline in paste
            # Add a new line (always for Enter, and for ASCII 10 during paste)
            line = self.lines[self.cursor_line]
            before = line[:self.cursor_col]
            after = line[self.cursor_col:]
            self.lines[self.cursor_line] = before
            self.lines.insert(self.cursor_line + 1, after)
            self.cursor_line += 1
            self.cursor_col = 0
            self._update_scroll()
            return True

        elif key == 0:  # Ctrl+Space as alternative submit (works in some terminals)
            text = self.get_text()
            if text.strip() and self.on_submit:
                self.history.append(text)
                self.on_submit(text)
                self.clear_text()
                self.history_pos = -1
            return True

        elif key == 22:  # Ctrl+V - paste (some terminals)
            # This is terminal-dependent; actual paste usually comes as text
            return True

        elif 32 <= key <= 126:  # Printable characters
            self._insert_char(chr(key))
            return True

        elif key == 9:  # Tab
            self._insert_text("    ")  # Insert 4 spaces
            return True

        return False


class StatusBar(Component):
    """Status bar component for displaying information."""

    def __init__(self, window: Any):
        """Initialize status bar."""
        super().__init__(window)
        self.text = ""
        self.alignment = Alignment.CENTER
        self.color_pair = None

    def set_text(self, text: str, alignment: Alignment = Alignment.CENTER, color_pair: Optional[int] = None):
        """Set status bar text."""
        self.text = text
        self.alignment = alignment
        self.color_pair = color_pair

    def draw(self):
        """Draw the status bar."""
        self.clear()
        height, width = self.window.getmaxyx()

        if not self.text:
            self.refresh()
            return

        # Calculate position based on alignment
        text_len = len(self.text)
        if self.alignment == Alignment.CENTER:
            x = max(0, (width - text_len) // 2)
        elif self.alignment == Alignment.RIGHT:
            x = max(0, width - text_len - 1)
        else:  # LEFT
            x = 0

        # Draw text
        try:
            if self.color_pair is not None:
                self.window.attron(curses.color_pair(self.color_pair))
            self.window.addstr(0, x, self.text[:width])
            if self.color_pair is not None:
                self.window.attroff(curses.color_pair(self.color_pair))
        except curses.error:
            pass

        self.refresh()


class SelectionDialog(Component):
    """Selection dialog component for choosing from a list."""

    def __init__(self, window: Any, title: str = "Select an option"):
        """Initialize selection dialog."""
        super().__init__(window)
        self.title = title
        self.options: List[str] = []
        self.selected_index = 0
        self.on_select: Optional[Callable[[str, int], None]] = None
        self.on_cancel: Optional[Callable[[], None]] = None

    def set_options(self, options: List[str]):
        """Set the list of options."""
        self.options = options
        self.selected_index = 0

    def draw(self):
        """Draw the selection dialog."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Draw border
        self.window.border()

        # Draw title
        title_x = max(1, (width - len(self.title) - 2) // 2)
        try:
            self.window.addstr(0, title_x, f" {self.title} ")
        except curses.error:
            pass

        # Calculate visible options
        content_height = height - 4  # Border + title + instructions
        start_idx = max(0, self.selected_index - content_height // 2)
        end_idx = min(len(self.options), start_idx + content_height)

        # Draw options
        y = 2
        for i in range(start_idx, end_idx):
            if y >= height - 2:
                break

            option = self.options[i]
            if len(option) > width - 6:
                option = option[:width-9] + "..."

            if i == self.selected_index:
                # Highlight selected option
                try:
                    self.window.attron(curses.A_REVERSE)
                    self.window.addstr(y, 2, f"> {option}".ljust(width-4))
                    self.window.attroff(curses.A_REVERSE)
                except curses.error:
                    pass
            else:
                try:
                    self.window.addstr(y, 2, f"  {option}")
                except curses.error:
                    pass
            y += 1

        # Draw instructions
        instructions = "↑/↓: Navigate | Enter: Select | ESC: Cancel"
        try:
            self.window.addstr(height - 1, 2, instructions[:width-4])
        except curses.error:
            pass

        self.refresh()

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input."""
        if key == curses.KEY_UP:
            if self.selected_index > 0:
                self.selected_index -= 1
            return True

        elif key == curses.KEY_DOWN:
            if self.selected_index < len(self.options) - 1:
                self.selected_index += 1
            return True

        elif key == curses.KEY_HOME:
            self.selected_index = 0
            return True

        elif key == curses.KEY_END:
            self.selected_index = len(self.options) - 1
            return True

        elif key == ord('\n') or key == curses.KEY_ENTER or key == 10:
            # Select current option
            if self.on_select and self.options:
                self.on_select(self.options[self.selected_index], self.selected_index)
            return True

        elif key == 27:  # ESC
            if self.on_cancel:
                self.on_cancel()
            return True

        return False


class ProgressBar(Component):
    """Progress bar component for showing task progress."""

    def __init__(self, window: Any, label: str = "Progress"):
        """Initialize progress bar."""
        super().__init__(window)
        self.label = label
        self.progress = 0.0  # 0.0 to 1.0
        self.show_percentage = True
        self.char_filled = '█'
        self.char_empty = '░'
        self.color_pair = None

    def set_progress(self, value: float):
        """Set progress value (0.0 to 1.0)."""
        self.progress = max(0.0, min(1.0, value))

    def draw(self):
        """Draw the progress bar."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Calculate bar dimensions
        label_text = f"{self.label}: "
        percent_text = f" {int(self.progress * 100)}%" if self.show_percentage else ""
        bar_width = width - len(label_text) - len(percent_text) - 2

        if bar_width > 0:
            filled = int(bar_width * self.progress)
            empty = bar_width - filled

            bar = self.char_filled * filled + self.char_empty * empty

            try:
                # Draw label
                self.window.addstr(0, 0, label_text)

                # Draw bar
                if self.color_pair is not None:
                    self.window.attron(curses.color_pair(self.color_pair))
                self.window.addstr(0, len(label_text), f"[{bar}]")
                if self.color_pair is not None:
                    self.window.attroff(curses.color_pair(self.color_pair))

                # Draw percentage
                if self.show_percentage:
                    self.window.addstr(0, len(label_text) + len(bar) + 2, percent_text)
            except curses.error:
                pass

        self.refresh()


class TabBar(Component):
    """Tab bar component for switching between views."""

    def __init__(self, window: Any):
        """Initialize tab bar."""
        super().__init__(window)
        self.tabs: List[str] = []
        self.selected_index = 0
        self.on_tab_change: Optional[Callable[[str, int], None]] = None

    def add_tab(self, label: str):
        """Add a new tab."""
        self.tabs.append(label)

    def set_tabs(self, tabs: List[str]):
        """Set all tabs at once."""
        self.tabs = tabs
        self.selected_index = 0

    def select_tab(self, index: int):
        """Select a tab by index."""
        if 0 <= index < len(self.tabs):
            self.selected_index = index
            if self.on_tab_change:
                self.on_tab_change(self.tabs[index], index)

    def draw(self):
        """Draw the tab bar."""
        self.clear()
        height, width = self.window.getmaxyx()

        x = 1
        for i, tab in enumerate(self.tabs):
            if x >= width - 4:
                break

            # Add separator
            if i > 0 and x < width - 1:
                try:
                    self.window.addstr(0, x, "|")
                except curses.error:
                    pass
                x += 1

            # Draw tab
            tab_text = f" {tab} "
            if x + len(tab_text) < width:
                try:
                    if i == self.selected_index:
                        self.window.attron(curses.A_REVERSE)
                    self.window.addstr(0, x, tab_text)
                    if i == self.selected_index:
                        self.window.attroff(curses.A_REVERSE)
                except curses.error:
                    pass
                x += len(tab_text)

        self.refresh()

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input for tab navigation."""
        if key == curses.KEY_LEFT:
            if self.selected_index > 0:
                self.select_tab(self.selected_index - 1)
            return True
        elif key == curses.KEY_RIGHT:
            if self.selected_index < len(self.tabs) - 1:
                self.select_tab(self.selected_index + 1)
            return True
        elif ord('1') <= key <= ord('9'):
            # Number keys select tabs directly
            index = key - ord('1')
            if index < len(self.tabs):
                self.select_tab(index)
                return True
        return False


class CheckboxList(Component):
    """Checkbox list component for multiple selections."""

    def __init__(self, window: Any, title: str = "Options"):
        """Initialize checkbox list."""
        super().__init__(window)
        self.title = title
        self.items: List[Tuple[str, bool]] = []  # (label, checked)
        self.selected_index = 0
        self.scroll_pos = 0
        self.on_change: Optional[Callable[[str, int, bool], None]] = None

    def add_item(self, label: str, checked: bool = False):
        """Add an item to the list."""
        self.items.append((label, checked))

    def set_items(self, items: List[Tuple[str, bool]]):
        """Set all items at once."""
        self.items = items
        self.selected_index = 0
        self.scroll_pos = 0

    def toggle_current(self):
        """Toggle the currently selected item."""
        if 0 <= self.selected_index < len(self.items):
            label, checked = self.items[self.selected_index]
            self.items[self.selected_index] = (label, not checked)
            if self.on_change:
                self.on_change(label, self.selected_index, not checked)

    def get_checked_items(self) -> List[str]:
        """Get list of checked item labels."""
        return [label for label, checked in self.items if checked]

    def draw(self):
        """Draw the checkbox list."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Draw title
        if self.title:
            try:
                self.window.addstr(0, 0, self.title[:width])
                self.window.addstr(1, 0, "-" * min(len(self.title), width))
            except curses.error:
                pass
            start_y = 2
        else:
            start_y = 0

        # Calculate visible items
        display_height = height - start_y - 1
        if self.selected_index < self.scroll_pos:
            self.scroll_pos = self.selected_index
        elif self.selected_index >= self.scroll_pos + display_height:
            self.scroll_pos = self.selected_index - display_height + 1

        # Draw items
        visible_items = self.items[self.scroll_pos:self.scroll_pos + display_height]
        for i, (label, checked) in enumerate(visible_items):
            y = start_y + i
            if y >= height - 1:
                break

            item_index = self.scroll_pos + i
            checkbox = "[X]" if checked else "[ ]"
            item_text = f"{checkbox} {label}"

            if len(item_text) > width - 2:
                item_text = item_text[:width-5] + "..."

            try:
                if item_index == self.selected_index:
                    self.window.attron(curses.A_REVERSE)
                self.window.addstr(y, 1, item_text)
                if item_index == self.selected_index:
                    self.window.attroff(curses.A_REVERSE)
            except curses.error:
                pass

        # Draw scroll indicator
        if len(self.items) > display_height:
            info = f"({self.selected_index + 1}/{len(self.items)})"
            try:
                self.window.addstr(height - 1, width - len(info) - 1, info)
            except curses.error:
                pass

        self.refresh()

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input."""
        if key == curses.KEY_UP:
            if self.selected_index > 0:
                self.selected_index -= 1
            return True
        elif key == curses.KEY_DOWN:
            if self.selected_index < len(self.items) - 1:
                self.selected_index += 1
            return True
        elif key == ord(' '):  # Space toggles
            self.toggle_current()
            return True
        elif key == ord('\n') or key == curses.KEY_ENTER or key == 10:
            self.toggle_current()
            return True
        return False


class Spinner(Component):
    """Animated spinner component for indicating activity."""

    def __init__(self, window: Any, label: str = "Loading"):
        """Initialize spinner."""
        super().__init__(window)
        self.label = label
        self.frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self.current_frame = 0
        self.active = False
        self.color_pair = None

    def start(self):
        """Start the spinner animation."""
        self.active = True
        self.current_frame = 0

    def stop(self):
        """Stop the spinner animation."""
        self.active = False

    def advance(self):
        """Advance to the next frame."""
        if self.active:
            self.current_frame = (self.current_frame + 1) % len(self.frames)

    def draw(self):
        """Draw the spinner."""
        self.clear()

        if self.active:
            spinner_char = self.frames[self.current_frame]
            text = f"{spinner_char} {self.label}"

            try:
                if self.color_pair is not None:
                    self.window.attron(curses.color_pair(self.color_pair))
                self.window.addstr(0, 0, text)
                if self.color_pair is not None:
                    self.window.attroff(curses.color_pair(self.color_pair))
            except curses.error:
                pass

        self.refresh()


class TodoList(Component):
    """Todo list component for displaying task progress."""

    def __init__(self, window: Any):
        """Initialize todo list."""
        super().__init__(window)
        self.todos: List[Tuple[str, str]] = []  # (status, task)
        self.scroll_pos = 0
        self.title = "Tasks"

        # Status symbols
        self.symbols = {
            'pending': '○',
            'in_progress': '◐',
            'completed': '●',
            'failed': '✗'
        }

        # Status colors (pair IDs)
        self.status_colors = {
            'pending': None,
            'in_progress': 3,  # Yellow
            'completed': 2,    # Green
            'failed': 4        # Red
        }

    def add_todo(self, task: str, status: str = 'pending'):
        """Add a todo item."""
        self.todos.append((status, task))

    def update_todo(self, index: int, status: str):
        """Update the status of a todo item."""
        if 0 <= index < len(self.todos):
            _, task = self.todos[index]
            self.todos[index] = (status, task)

    def clear_todos(self):
        """Clear all todos."""
        self.todos.clear()
        self.scroll_pos = 0

    def draw(self):
        """Draw the todo list."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Draw title
        try:
            self.window.attron(curses.A_BOLD)
            self.window.addstr(0, 0, f"═══ {self.title} ═══")
            self.window.attroff(curses.A_BOLD)
        except curses.error:
            pass

        # Calculate visible area
        start_y = 2
        display_height = height - start_y - 1

        # Handle scrolling
        visible_todos = self.todos[self.scroll_pos:self.scroll_pos + display_height]

        # Draw todos
        for i, (status, task) in enumerate(visible_todos):
            y = start_y + i
            if y >= height - 1:
                break

            symbol = self.symbols.get(status, '?')
            color = self.status_colors.get(status)

            # Truncate task if too long
            max_task_width = width - 4
            display_task = task[:max_task_width-3] + "..." if len(task) > max_task_width else task

            try:
                # Draw status symbol with color
                if color is not None:
                    self.window.attron(curses.color_pair(color))
                self.window.addstr(y, 1, symbol)
                if color is not None:
                    self.window.attroff(curses.color_pair(color))

                # Draw task text
                self.window.addstr(y, 3, display_task)
            except curses.error:
                pass

        # Draw scroll indicator if needed
        if len(self.todos) > display_height:
            info = f"({self.scroll_pos + 1}-{min(self.scroll_pos + display_height, len(self.todos))}/{len(self.todos)})"
            try:
                self.window.addstr(height - 1, width - len(info) - 1, info)
            except curses.error:
                pass

        self.refresh()

    def handle_key(self, key: int) -> bool:
        """Handle scrolling keys."""
        height = self.window.getmaxyx()[0]
        display_height = height - 3

        if key == curses.KEY_UP:
            if self.scroll_pos > 0:
                self.scroll_pos -= 1
            return True
        elif key == curses.KEY_DOWN:
            max_scroll = max(0, len(self.todos) - display_height)
            if self.scroll_pos < max_scroll:
                self.scroll_pos += 1
            return True
        elif key == curses.KEY_PPAGE:  # Page Up
            self.scroll_pos = max(0, self.scroll_pos - 2)  # Scroll up by 2 lines
            return True
        elif key == curses.KEY_NPAGE:  # Page Down
            max_scroll = max(0, len(self.todos) - display_height)
            self.scroll_pos = min(max_scroll, self.scroll_pos + 2)  # Scroll down by 2 lines
            return True
        return False


class ToolCallDisplay(Component):
    """Component for displaying tool/function calls with status."""

    def __init__(self, window: Any):
        """Initialize tool call display."""
        super().__init__(window)
        self.tool_calls: List[Dict[str, Any]] = []
        self.scroll_pos = 0
        self.compact_mode = True  # Show compact or detailed view

    def add_tool_call(self, name: str, params: Dict[str, Any], status: str = 'running', result: Optional[str] = None):
        """
        Add a tool call to the display.

        Args:
            name: Tool/function name
            params: Parameters passed to the tool
            status: 'running', 'success', 'error'
            result: Result or error message
        """
        # Sanitize params to avoid showing long content
        sanitized_params = {}
        for key, value in params.items():
            if isinstance(value, str):
                # Truncate long strings (like file contents)
                if len(value) > 100:
                    sanitized_params[key] = value[:50] + "..." + value[-20:] if len(value) > 70 else value[:97] + "..."
                else:
                    sanitized_params[key] = value
            elif isinstance(value, (list, dict)):
                # For complex types, just show type and size
                if isinstance(value, list):
                    sanitized_params[key] = f"<list of {len(value)} items>"
                else:
                    sanitized_params[key] = f"<dict with {len(value)} keys>"
            else:
                sanitized_params[key] = value

        # Sanitize result to avoid long outputs
        if result and len(result) > 100:
            result = result[:80] + "..." if len(result) > 80 else result

        self.tool_calls.append({
            'name': name,
            'params': sanitized_params,
            'status': status,
            'result': result
        })

    def update_tool_status(self, index: int, status: str, result: Optional[str] = None):
        """Update the status of a tool call."""
        if 0 <= index < len(self.tool_calls):
            self.tool_calls[index]['status'] = status
            if result is not None:
                self.tool_calls[index]['result'] = result

    def draw(self):
        """Draw the tool call display."""
        self.clear()
        height, width = self.window.getmaxyx()

        # Status indicators
        status_symbols = {
            'running': '⟳',
            'success': '✓',
            'error': '✗'
        }

        status_colors = {
            'running': 3,  # Yellow
            'success': 2,  # Green
            'error': 4     # Red
        }

        y = 0
        for tool_call in self.tool_calls[self.scroll_pos:]:
            if y >= height:
                break

            symbol = status_symbols.get(tool_call['status'], '?')
            color = status_colors.get(tool_call['status'])
            name = tool_call['name']

            if self.compact_mode:
                # Compact mode: one line per tool
                line = f"{symbol} {name}"
                if tool_call['params']:
                    # Show first param as hint
                    first_param = list(tool_call['params'].items())[0] if tool_call['params'] else ('', '')
                    if first_param[0]:
                        param_hint = f"({first_param[0]}={str(first_param[1])[:20]}...)"
                        line += f" {param_hint}"

                if len(line) > width - 2:
                    line = line[:width-5] + "..."

                try:
                    if color is not None:
                        self.window.attron(curses.color_pair(color))
                    self.window.addstr(y, 0, line)
                    if color is not None:
                        self.window.attroff(curses.color_pair(color))
                except curses.error:
                    pass
                y += 1
            else:
                # Detailed mode: multiple lines per tool
                try:
                    # Tool name with status
                    if color is not None:
                        self.window.attron(curses.color_pair(color))
                    self.window.addstr(y, 0, f"{symbol} {name}")
                    if color is not None:
                        self.window.attroff(curses.color_pair(color))
                    y += 1

                    # Parameters (indented)
                    if y < height and tool_call['params']:
                        for key, value in tool_call['params'].items():
                            if y >= height:
                                break
                            param_line = f"  {key}: {str(value)[:width-10]}"
                            if len(param_line) > width - 2:
                                param_line = param_line[:width-5] + "..."
                            self.window.addstr(y, 0, param_line)
                            y += 1

                    # Result (if available)
                    if y < height and tool_call['result']:
                        result_line = f"  → {tool_call['result'][:width-6]}"
                        if len(result_line) > width - 2:
                            result_line = result_line[:width-5] + "..."
                        self.window.addstr(y, 0, result_line)
                        y += 1

                    # Separator
                    if y < height:
                        y += 1
                except curses.error:
                    pass

        self.refresh()

    def toggle_mode(self):
        """Toggle between compact and detailed view."""
        self.compact_mode = not self.compact_mode

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input."""
        if key == ord('d'):  # 'd' for detail toggle
            self.toggle_mode()
            return True
        elif key == curses.KEY_UP:
            if self.scroll_pos > 0:
                self.scroll_pos -= 1
            return True
        elif key == curses.KEY_DOWN:
            if self.scroll_pos < len(self.tool_calls) - 1:
                self.scroll_pos += 1
            return True
        return False


class MessageList(Component):
    """Enhanced message list component for displaying chat-like messages with metadata."""

    def __init__(self, window: Any):
        """Initialize message list."""
        super().__init__(window)
        self.messages: List[Dict[str, Any]] = []
        self.scroll_pos = 0
        self.auto_scroll = True
        self.show_metadata = True

    def add_message(self, sender: str, text: str, color_pair: Optional[int] = None,
                    metadata: Optional[Dict[str, Any]] = None):
        """
        Add a message to the list.

        Args:
            sender: Message sender
            text: Message text
            color_pair: Color pair ID
            metadata: Optional metadata (timestamp, tokens, etc.)
        """
        self.messages.append({
            'sender': sender,
            'text': text,
            'color': color_pair,
            'metadata': metadata or {}
        })
        if self.auto_scroll:
            self.scroll_to_bottom()

    def add_tool_message(self, tool_name: str, params: Dict[str, Any], result: str,
                         status: str = 'success'):
        """Add a tool call message with special formatting."""
        # Format tool call as a special message
        param_str = ', '.join(f"{k}={v}" for k, v in params.items())
        text = f"[Tool: {tool_name}({param_str})]"
        if result:
            text += f"\n→ {result}"

        color = 2 if status == 'success' else 4  # Green for success, red for error
        self.add_message("Tool", text, color, {'type': 'tool', 'status': status})

    def add_todo_update(self, todos: List[Tuple[str, str]]):
        """Add a todo list update message."""
        text = "Todo List Updated:\n"
        for status, task in todos:
            symbol = '●' if status == 'completed' else '○'
            text += f"  {symbol} {task}\n"

        self.add_message("System", text.strip(), 3, {'type': 'todo'})

    def scroll_to_bottom(self):
        """Scroll to show the latest messages."""
        height = self.window.getmaxyx()[0]
        # Calculate total lines needed for all messages
        total_lines = 0
        for msg in self.messages:
            total_lines += self._calculate_message_lines(msg['text'])

        # Set scroll position to show the bottom messages
        # The +1 ensures we see the very last line
        self.scroll_pos = max(0, total_lines - height + 1)

    def scroll_up(self, lines: int = 1):
        """Scroll up by specified lines."""
        self.scroll_pos = max(0, self.scroll_pos - lines)
        self.auto_scroll = False  # Disable auto-scroll when user scrolls manually

    def scroll_down(self, lines: int = 1):
        """Scroll down by specified lines."""
        height = self.window.getmaxyx()[0]
        # Calculate total lines needed for all messages
        total_lines = 0
        for msg in self.messages:
            total_lines += self._calculate_message_lines(msg['text'])

        max_scroll = max(0, total_lines - height + 1)
        self.scroll_pos = min(max_scroll, self.scroll_pos + lines)

        # Re-enable auto-scroll if we're at the bottom
        if self.scroll_pos >= max_scroll:
            self.auto_scroll = True

    def _calculate_message_lines(self, text: str) -> int:
        """Calculate how many lines a message will take."""
        width = self.window.getmaxyx()[1]
        lines = text.split('\n')
        total = 1  # Start with 1 for the sender line

        # Calculate lines needed for the text
        for line in lines:
            if len(line) > width - 2:  # Account for 2-char indent
                # Calculate wrapped lines
                total += (len(line) + width - 3) // (width - 2)
            else:
                total += 1

        return total

    def draw(self):
        """Draw the message list."""
        self.clear()
        height, width = self.window.getmaxyx()

        y = 0
        total_lines = 0

        for msg in self.messages:
            sender = msg['sender']
            text = msg['text']
            color = msg.get('color')

            # Check if we should skip the sender line
            if total_lines < self.scroll_pos:
                total_lines += 1
                if total_lines <= self.scroll_pos:
                    # Skip the sender line completely
                    pass
                else:
                    # Draw sender line
                    if y < height:
                        try:
                            if color is not None:
                                self.window.attron(curses.color_pair(color) | curses.A_BOLD)
                            self.window.addstr(y, 0, f"{sender}:")
                            if color is not None:
                                self.window.attroff(curses.color_pair(color) | curses.A_BOLD)
                        except curses.error:
                            pass
                        y += 1
            else:
                # Draw sender line
                if y < height:
                    try:
                        if color is not None:
                            self.window.attron(curses.color_pair(color) | curses.A_BOLD)
                        self.window.addstr(y, 0, f"{sender}:")
                        if color is not None:
                            self.window.attroff(curses.color_pair(color) | curses.A_BOLD)
                    except curses.error:
                        pass
                    y += 1

            # Draw message text line by line
            for line in text.split('\n'):
                if len(line) > width - 2:
                    # Handle wrapped lines
                    for i in range(0, len(line), width - 2):
                        if total_lines < self.scroll_pos:
                            total_lines += 1
                        else:
                            if y >= height:
                                break
                            try:
                                self.window.addstr(y, 2, line[i:i+width-2])
                            except curses.error:
                                pass
                            y += 1
                else:
                    # Handle non-wrapped lines
                    if total_lines < self.scroll_pos:
                        total_lines += 1
                    else:
                        if y >= height:
                            break
                        try:
                            self.window.addstr(y, 2, line)
                        except curses.error:
                            pass
                        y += 1

            if y >= height:
                break

        self.refresh()

    # Key handling removed - now handled directly in UIController