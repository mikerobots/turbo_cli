"""
UI Components Module - Reusable UI components

This module contains the individual UI components that make up the terminal interface.
Each component is self-contained and can be used independently.
"""

import curses
import textwrap
from typing import List, Optional, Tuple, Any
from dataclasses import dataclass


@dataclass
class MenuItem:
    """Menu item for selection menus"""
    label: str
    value: Any
    selected: bool = False


class TextBuffer:
    """
    Buffer for managing scrollable text content.
    
    This component handles the main message display area with scrolling support.
    """
    
    def __init__(self, max_lines: int = 10000):
        """
        Initialize the text buffer.
        
        Args:
            max_lines: Maximum number of lines to keep in buffer
        """
        self.lines: List[Tuple[str, int]] = []  # (text, color_pair)
        self.scroll_offset = 0
        self.max_lines = max_lines
        
    def add_line(self, text: str, color_pair: int = 1):
        """Add a line to the buffer"""
        self.lines.append((text, color_pair))
        
        # Trim buffer if it exceeds max_lines
        if len(self.lines) > self.max_lines:
            self.lines = self.lines[-self.max_lines:]
            
    def add_text(self, text: str, color_pair: int = 1):
        """Add text that may contain multiple lines"""
        for line in text.split('\n'):
            self.add_line(line, color_pair)
            
    def get_visible_lines(self, start: int, count: int) -> List[Tuple[str, int]]:
        """Get visible lines for display"""
        end = min(start + count, len(self.lines))
        return self.lines[start:end]
        
    def scroll_up(self, lines: int = 1):
        """Scroll up by specified lines"""
        self.scroll_offset = max(0, self.scroll_offset - lines)
        
    def scroll_down(self, lines: int = 1):
        """Scroll down by specified lines"""
        self.scroll_offset = min(len(self.lines) - 1, self.scroll_offset + lines)
        
    def scroll_to_bottom(self):
        """Scroll to bottom of buffer"""
        # Don't set offset to last line index, keep it at 0 for auto-scroll
        # The display logic should show the most recent lines
        self.scroll_offset = 0
        
    def clear(self):
        """Clear the buffer"""
        self.lines.clear()
        self.scroll_offset = 0


class InputBox:
    """
    Multi-line input box with Unix key bindings.
    
    This component provides a text input area with full editing capabilities
    including history, word navigation, and line editing commands.
    """
    
    def __init__(self, history_size: int = 100):
        """
        Initialize the input box.
        
        Args:
            history_size: Maximum number of history entries
        """
        self.text = ""
        self.cursor_pos = 0
        self.history: List[str] = []
        self.history_index = -1
        self.temp_text = ""
        self.history_size = history_size
        
    def insert_char(self, char: str):
        """Insert character at cursor position"""
        self.text = self.text[:self.cursor_pos] + char + self.text[self.cursor_pos:]
        self.cursor_pos += 1
        
    def delete_char(self):
        """Delete character before cursor (backspace)"""
        if self.cursor_pos > 0:
            self.text = self.text[:self.cursor_pos-1] + self.text[self.cursor_pos:]
            self.cursor_pos -= 1
            
    def delete_forward(self):
        """Delete character at cursor (delete)"""
        if self.cursor_pos < len(self.text):
            self.text = self.text[:self.cursor_pos] + self.text[self.cursor_pos+1:]
            
    def move_cursor_left(self):
        """Move cursor left"""
        self.cursor_pos = max(0, self.cursor_pos - 1)
        
    def move_cursor_right(self):
        """Move cursor right"""
        self.cursor_pos = min(len(self.text), self.cursor_pos + 1)
        
    def move_cursor_home(self):
        """Move cursor to beginning (Ctrl-A)"""
        self.cursor_pos = 0
        
    def move_cursor_end(self):
        """Move cursor to end (Ctrl-E)"""
        self.cursor_pos = len(self.text)
        
    def kill_to_end(self):
        """Delete from cursor to end of line (Ctrl-K)"""
        self.text = self.text[:self.cursor_pos]
        
    def kill_line(self):
        """Delete entire line (Ctrl-U)"""
        self.text = ""
        self.cursor_pos = 0
        
    def move_word_left(self):
        """Move cursor to previous word (Alt-B)"""
        if self.cursor_pos > 0:
            # Skip any spaces
            while self.cursor_pos > 0 and self.text[self.cursor_pos-1].isspace():
                self.cursor_pos -= 1
            # Skip word characters
            while self.cursor_pos > 0 and not self.text[self.cursor_pos-1].isspace():
                self.cursor_pos -= 1
                
    def move_word_right(self):
        """Move cursor to next word (Alt-F)"""
        if self.cursor_pos < len(self.text):
            # Skip word characters
            while self.cursor_pos < len(self.text) and not self.text[self.cursor_pos].isspace():
                self.cursor_pos += 1
            # Skip any spaces
            while self.cursor_pos < len(self.text) and self.text[self.cursor_pos].isspace():
                self.cursor_pos += 1
                
    def delete_word_left(self):
        """Delete word before cursor (Ctrl-W)"""
        if self.cursor_pos > 0:
            end_pos = self.cursor_pos
            # Skip any spaces
            while self.cursor_pos > 0 and self.text[self.cursor_pos-1].isspace():
                self.cursor_pos -= 1
            # Skip word characters
            while self.cursor_pos > 0 and not self.text[self.cursor_pos-1].isspace():
                self.cursor_pos -= 1
            self.text = self.text[:self.cursor_pos] + self.text[end_pos:]
            
    def add_to_history(self, text: str):
        """Add text to command history"""
        if text and (not self.history or self.history[-1] != text):
            self.history.append(text)
            
            # Trim history if needed
            if len(self.history) > self.history_size:
                self.history = self.history[-self.history_size:]
                
        self.history_index = -1
        self.temp_text = ""
        
    def history_up(self):
        """Navigate to previous history entry"""
        if self.history:
            if self.history_index == -1:
                self.temp_text = self.text
                self.history_index = len(self.history) - 1
            elif self.history_index > 0:
                self.history_index -= 1
            self.text = self.history[self.history_index]
            self.cursor_pos = len(self.text)
            
    def history_down(self):
        """Navigate to next history entry"""
        if self.history_index != -1:
            if self.history_index < len(self.history) - 1:
                self.history_index += 1
                self.text = self.history[self.history_index]
            else:
                self.history_index = -1
                self.text = self.temp_text
            self.cursor_pos = len(self.text)
            
    def clear(self):
        """Clear input box"""
        self.text = ""
        self.cursor_pos = 0
        self.history_index = -1
        self.temp_text = ""
        
    def get_lines(self, width: int) -> List[str]:
        """Get wrapped lines for display"""
        if not self.text:
            return [""]
        return textwrap.wrap(self.text, width) or [""]
        
    def get_cursor_position(self, width: int) -> Tuple[int, int]:
        """Get cursor position as (row, col) for wrapped text"""
        if not self.text:
            return (0, 0)
            
        lines = self.get_lines(width)
        chars_before = self.cursor_pos
        
        for row, line in enumerate(lines):
            if chars_before <= len(line):
                return (row, chars_before)
            chars_before -= len(line)
            # Account for space between wrapped lines
            if chars_before > 0:
                chars_before -= 1
                
        # Cursor at end
        return (len(lines) - 1, len(lines[-1]))


class SelectionMenu:
    """
    Selection menu with arrow key navigation.
    
    This component provides an interactive menu for selecting options.
    """
    
    def __init__(self, title: str, items: List[MenuItem], allow_multiple: bool = False):
        """
        Initialize the selection menu.
        
        Args:
            title: Menu title
            items: List of menu items
            allow_multiple: Allow multiple selections
        """
        self.title = title
        self.items = items
        self.current_index = 0
        self.allow_multiple = allow_multiple
        
    def move_up(self):
        """Move selection up"""
        self.current_index = max(0, self.current_index - 1)
        
    def move_down(self):
        """Move selection down"""
        self.current_index = min(len(self.items) - 1, self.current_index + 1)
        
    def toggle_selection(self):
        """Toggle current item selection"""
        if self.allow_multiple:
            self.items[self.current_index].selected = not self.items[self.current_index].selected
        else:
            # Single selection - clear others
            for i, item in enumerate(self.items):
                item.selected = (i == self.current_index)
                
    def get_selected(self) -> List[MenuItem]:
        """Get selected items"""
        if self.allow_multiple:
            return [item for item in self.items if item.selected]
        else:
            return [self.items[self.current_index]] if self.items else []
            
    def reset(self):
        """Reset menu to initial state"""
        self.current_index = 0
        for item in self.items:
            item.selected = False


class AlertDialog:
    """
    Alert dialog with message and OK button.
    
    This component provides a modal dialog for displaying alerts.
    """
    
    def __init__(self, title: str, message: str, buttons: Optional[List[str]] = None):
        """
        Initialize the alert dialog.
        
        Args:
            title: Dialog title
            message: Dialog message
            buttons: Optional list of button labels (default: ["OK"])
        """
        self.title = title
        self.message = message
        self.buttons = buttons or ["OK"]
        self.selected_button = 0
        
    def select_next_button(self):
        """Select next button"""
        self.selected_button = (self.selected_button + 1) % len(self.buttons)
        
    def select_previous_button(self):
        """Select previous button"""
        self.selected_button = (self.selected_button - 1) % len(self.buttons)
        
    def get_selected_button(self) -> str:
        """Get the currently selected button"""
        return self.buttons[self.selected_button] if self.buttons else "OK"