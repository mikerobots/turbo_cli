#!/usr/bin/env python3
"""
Terminal UI for AI Chat Application
Features:
- Streaming text display with scrolling
- Multi-line input box with Unix key bindings
- Color support
- Command history
- Selection menus
- Alert dialogs
- Escape key handling
- Special '/' command detection
"""

import curses
import textwrap
from typing import List, Optional, Callable, Tuple, Any
from enum import Enum
from dataclasses import dataclass


class Colors:
    """Color pairs for the terminal UI"""
    DEFAULT = 1
    INPUT = 2
    HEADER = 3
    ERROR = 4
    SUCCESS = 5
    WARNING = 6
    MENU_SELECTED = 7
    MENU_NORMAL = 8
    ALERT = 9
    STATUS = 10
    INPUT_BORDER = 11
    
    @staticmethod
    def init_colors():
        """Initialize color pairs"""
        # Check if we can use extended colors for periwinkle
        if curses.can_change_color() and curses.COLORS >= 256:
            # Define a periwinkle color (light blue-purple)
            # RGB values for periwinkle: approximately (204, 204, 255)
            curses.init_color(99, 800, 800, 1000)  # Light periwinkle
            periwinkle = 99
        elif curses.COLORS >= 256:
            # Use color 147 which is a light purple-blue in 256 color mode
            periwinkle = 147
        else:
            # Fallback to cyan for terminals with limited colors
            periwinkle = curses.COLOR_CYAN
            
        curses.init_pair(Colors.DEFAULT, curses.COLOR_WHITE, curses.COLOR_BLACK)
        curses.init_pair(Colors.INPUT, curses.COLOR_WHITE, curses.COLOR_BLACK)
        curses.init_pair(Colors.HEADER, curses.COLOR_BLUE, curses.COLOR_BLACK)
        curses.init_pair(Colors.ERROR, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(Colors.SUCCESS, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(Colors.WARNING, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(Colors.MENU_SELECTED, curses.COLOR_BLACK, curses.COLOR_WHITE)
        curses.init_pair(Colors.MENU_NORMAL, curses.COLOR_WHITE, curses.COLOR_BLACK)
        curses.init_pair(Colors.ALERT, curses.COLOR_WHITE, curses.COLOR_RED)
        curses.init_pair(Colors.STATUS, periwinkle, curses.COLOR_BLACK)
        curses.init_pair(Colors.INPUT_BORDER, curses.COLOR_WHITE, curses.COLOR_BLACK)


class InputMode(Enum):
    """Input modes for the UI"""
    NORMAL = "normal"
    MENU = "menu"
    ALERT = "alert"


@dataclass
class MenuItem:
    """Menu item for selection menus"""
    label: str
    value: Any
    selected: bool = False


class TextBuffer:
    """Buffer for managing scrollable text content"""
    
    def __init__(self):
        self.lines: List[Tuple[str, int]] = []  # (text, color_pair)
        self.scroll_offset = 0
        
    def add_line(self, text: str, color_pair: int = Colors.DEFAULT):
        """Add a line to the buffer"""
        self.lines.append((text, color_pair))
        
    def add_text(self, text: str, color_pair: int = Colors.DEFAULT):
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
        self.scroll_offset = max(0, len(self.lines) - 1)


class InputBox:
    """Multi-line input box with Unix key bindings"""
    
    def __init__(self):
        self.text = ""
        self.cursor_pos = 0
        self.history: List[str] = []
        self.history_index = -1
        self.temp_text = ""
        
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
    """Selection menu with arrow key navigation"""
    
    def __init__(self, title: str, items: List[MenuItem], allow_multiple: bool = False):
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
            return [self.items[self.current_index]]


class AlertDialog:
    """Alert dialog with message and OK button"""
    
    def __init__(self, title: str, message: str):
        self.title = title
        self.message = message


class TerminalUI:
    """Main Terminal UI class"""
    
    def __init__(self):
        self.stdscr = None
        self.text_buffer = TextBuffer()
        self.input_box = InputBox()
        self.mode = InputMode.NORMAL
        self.current_menu: Optional[SelectionMenu] = None
        self.current_alert: Optional[AlertDialog] = None
        self.running = True
        self.status_text = ""  # Text to display below input box
        
        # Callbacks
        self.on_submit: Optional[Callable[[str], None]] = None
        self.on_slash_command: Optional[Callable[[], None]] = None
        self.on_escape: Optional[Callable[[], None]] = None
        self.on_menu_select: Optional[Callable[[List[MenuItem]], None]] = None
        
    def init_curses(self, stdscr):
        """Initialize curses settings"""
        self.stdscr = stdscr
        curses.curs_set(1)  # Show cursor
        curses.start_color()
        
        # Try to use 256 colors if available
        if curses.COLORS >= 256:
            curses.use_default_colors()
            
        Colors.init_colors()
        self.stdscr.keypad(True)
        self.stdscr.timeout(100)  # Non-blocking input with 100ms timeout
        
    def get_dimensions(self) -> Tuple[int, int, int, int]:
        """Get terminal dimensions and calculate areas"""
        height, width = self.stdscr.getmaxyx()
        
        # Calculate input area height (dynamic based on content)
        input_lines = self.input_box.get_lines(width - 2)
        input_height = min(len(input_lines) + 2, height // 3)  # Max 1/3 of screen
        
        # Status area height (1 line if status text exists, 0 otherwise)
        status_height = 1 if self.status_text else 0
        
        # Text area takes remaining space
        text_height = height - input_height - status_height - 1  # -1 for separator
        
        return text_height, input_height, status_height, width
        
    def draw_text_area(self, height: int, width: int):
        """Draw the scrollable text area"""
        # Draw border
        self.stdscr.attron(curses.color_pair(Colors.HEADER))
        self.stdscr.addstr(0, 0, "─" * width)
        self.stdscr.attroff(curses.color_pair(Colors.HEADER))
        
        # Draw text content
        visible_lines = self.text_buffer.get_visible_lines(
            self.text_buffer.scroll_offset, 
            height - 1
        )
        
        for i, (text, color) in enumerate(visible_lines):
            y = i + 1
            if y < height:
                # Truncate or pad text to fit width
                display_text = text[:width-1].ljust(width-1)
                self.stdscr.attron(curses.color_pair(color))
                try:
                    self.stdscr.addstr(y, 0, display_text)
                except curses.error:
                    pass  # Ignore errors at screen edge
                self.stdscr.attroff(curses.color_pair(color))
                
    def draw_input_area(self, y: int, height: int, width: int):
        """Draw the input area"""
        # Draw separator
        self.stdscr.attron(curses.color_pair(Colors.HEADER))
        self.stdscr.addstr(y, 0, "─" * width)
        self.stdscr.attroff(curses.color_pair(Colors.HEADER))
        
        # Draw input box border with white color
        self.stdscr.attron(curses.color_pair(Colors.INPUT_BORDER) | curses.A_BOLD)
        for i in range(1, height - 1):
            try:
                self.stdscr.addstr(y + i, 0, "│")
                self.stdscr.addstr(y + i, width - 1, "│")
            except curses.error:
                pass
        self.stdscr.attroff(curses.color_pair(Colors.INPUT_BORDER) | curses.A_BOLD)
                
        # Draw input text
        self.stdscr.attron(curses.color_pair(Colors.INPUT))
        lines = self.input_box.get_lines(width - 2)
        for i, line in enumerate(lines):
            if i < height - 2:
                try:
                    self.stdscr.addstr(y + i + 1, 1, line[:width-2])
                except curses.error:
                    pass
        self.stdscr.attroff(curses.color_pair(Colors.INPUT))
                    
        # Position cursor
        cursor_row, cursor_col = self.input_box.get_cursor_position(width - 2)
        if cursor_row < height - 2:
            try:
                self.stdscr.move(y + cursor_row + 1, cursor_col + 1)
            except curses.error:
                pass
        
    def draw_menu(self):
        """Draw selection menu"""
        if not self.current_menu:
            return
            
        height, width = self.stdscr.getmaxyx()
        menu_height = len(self.current_menu.items) + 4
        menu_width = max(len(self.current_menu.title) + 4, 
                        max(len(item.label) for item in self.current_menu.items) + 6)
        
        # Center the menu
        y = (height - menu_height) // 2
        x = (width - menu_width) // 2
        
        # Draw menu box
        self.stdscr.attron(curses.color_pair(Colors.MENU_NORMAL))
        for i in range(menu_height):
            try:
                self.stdscr.addstr(y + i, x, " " * menu_width)
            except curses.error:
                pass
                
        # Draw title
        title_x = x + (menu_width - len(self.current_menu.title)) // 2
        self.stdscr.addstr(y + 1, title_x, self.current_menu.title)
        
        # Draw items
        for i, item in enumerate(self.current_menu.items):
            item_y = y + 3 + i
            if i == self.current_menu.current_index:
                self.stdscr.attron(curses.color_pair(Colors.MENU_SELECTED))
                
            prefix = "[X] " if item.selected else "[ ] "
            text = prefix + item.label
            self.stdscr.addstr(item_y, x + 2, text[:menu_width-4])
            
            if i == self.current_menu.current_index:
                self.stdscr.attroff(curses.color_pair(Colors.MENU_SELECTED))
                
        self.stdscr.attroff(curses.color_pair(Colors.MENU_NORMAL))
        
    def draw_alert(self):
        """Draw alert dialog"""
        if not self.current_alert:
            return
            
        height, width = self.stdscr.getmaxyx()
        
        # Wrap message
        wrapped_lines = textwrap.wrap(self.current_alert.message, width - 10)
        alert_height = len(wrapped_lines) + 6
        alert_width = min(width - 4, max(len(self.current_alert.title) + 4, 
                                        max(len(line) for line in wrapped_lines) + 4))
        
        # Center the alert
        y = (height - alert_height) // 2
        x = (width - alert_width) // 2
        
        # Draw alert box
        self.stdscr.attron(curses.color_pair(Colors.ALERT))
        for i in range(alert_height):
            try:
                self.stdscr.addstr(y + i, x, " " * alert_width)
            except curses.error:
                pass
                
        # Draw title
        title_x = x + (alert_width - len(self.current_alert.title)) // 2
        self.stdscr.addstr(y + 1, title_x, self.current_alert.title)
        
        # Draw message
        for i, line in enumerate(wrapped_lines):
            self.stdscr.addstr(y + 3 + i, x + 2, line)
            
        # Draw OK button
        ok_text = "[ OK ]"
        ok_x = x + (alert_width - len(ok_text)) // 2
        self.stdscr.addstr(y + alert_height - 2, ok_x, ok_text)
        
        self.stdscr.attroff(curses.color_pair(Colors.ALERT))
        
    def handle_input(self, key: int):
        """Handle keyboard input"""
        if self.mode == InputMode.ALERT:
            if key in [curses.KEY_ENTER, ord('\n'), ord('\r'), 27]:  # Enter or ESC
                self.current_alert = None
                self.mode = InputMode.NORMAL
            return
            
        if self.mode == InputMode.MENU:
            if key == curses.KEY_UP:
                self.current_menu.move_up()
            elif key == curses.KEY_DOWN:
                self.current_menu.move_down()
            elif key == ord(' '):
                self.current_menu.toggle_selection()
            elif key in [curses.KEY_ENTER, ord('\n'), ord('\r')]:
                # Menu selection complete
                selected = self.current_menu.get_selected()
                self.mode = InputMode.NORMAL
                if self.on_menu_select:
                    self.on_menu_select(selected)
                self.current_menu = None
            elif key == 27:  # ESC
                self.current_menu = None
                self.mode = InputMode.NORMAL
            return
            
        # Normal input mode
        if key == curses.KEY_UP:
            self.input_box.history_up()
        elif key == curses.KEY_DOWN:
            self.input_box.history_down()
        elif key == curses.KEY_LEFT:
            self.input_box.move_cursor_left()
        elif key == curses.KEY_RIGHT:
            self.input_box.move_cursor_right()
        elif key == curses.KEY_HOME or key == 1:  # Ctrl-A
            self.input_box.move_cursor_home()
        elif key == curses.KEY_END or key == 5:  # Ctrl-E
            self.input_box.move_cursor_end()
        elif key == 11:  # Ctrl-K
            self.input_box.kill_to_end()
        elif key == 21:  # Ctrl-U
            self.input_box.kill_line()
        elif key == 23:  # Ctrl-W
            self.input_box.delete_word_left()
        elif key == curses.KEY_BACKSPACE or key == 127:
            self.input_box.delete_char()
        elif key == curses.KEY_DC:  # Delete key
            self.input_box.delete_forward()
        elif key == 27:  # ESC
            # Check for Alt combinations
            self.stdscr.nodelay(True)
            next_key = self.stdscr.getch()
            self.stdscr.nodelay(False)
            
            if next_key == ord('b'):  # Alt-B
                self.input_box.move_word_left()
            elif next_key == ord('f'):  # Alt-F
                self.input_box.move_word_right()
            elif next_key == -1:  # Just ESC
                if self.on_escape:
                    self.on_escape()
        elif key == ord('/'):
            if not self.input_box.text and self.on_slash_command:
                self.on_slash_command()
            else:
                self.input_box.insert_char('/')
        elif key in [curses.KEY_ENTER, ord('\n'), ord('\r')]:
            text = self.input_box.text
            if text:
                self.input_box.add_to_history(text)
                if self.on_submit:
                    self.on_submit(text)
                self.input_box.clear()
        elif key >= 32 and key < 127:  # Printable characters
            self.input_box.insert_char(chr(key))
        elif key == curses.KEY_PPAGE:  # Page Up
            self.text_buffer.scroll_up(5)
        elif key == curses.KEY_NPAGE:  # Page Down
            self.text_buffer.scroll_down(5)
            
    def add_message(self, text: str, color: int = Colors.DEFAULT):
        """Add a message to the text buffer"""
        self.text_buffer.add_text(text, color)
        self.text_buffer.scroll_to_bottom()
        
    def show_menu(self, title: str, items: List[str], allow_multiple: bool = False) -> SelectionMenu:
        """Show a selection menu"""
        menu_items = [MenuItem(label=item, value=item) for item in items]
        self.current_menu = SelectionMenu(title, menu_items, allow_multiple)
        self.mode = InputMode.MENU
        return self.current_menu
        
    def show_alert(self, title: str, message: str):
        """Show an alert dialog"""
        self.current_alert = AlertDialog(title, message)
        self.mode = InputMode.ALERT
        
    def draw_status_area(self, y: int, width: int):
        """Draw the status text area below input box"""
        if self.status_text:
            # Use bold light purple for status text
            self.stdscr.attron(curses.color_pair(Colors.STATUS) | curses.A_BOLD)
            # Center the status text
            status_x = (width - len(self.status_text)) // 2
            status_x = max(0, status_x)
            try:
                self.stdscr.addstr(y, status_x, self.status_text[:width])
            except curses.error:
                pass
            self.stdscr.attroff(curses.color_pair(Colors.STATUS) | curses.A_BOLD)
            
    def set_status(self, text: str):
        """Set the status text displayed below input box"""
        self.status_text = text
        
    def refresh(self):
        """Refresh the display"""
        if not self.stdscr:
            return
            
        self.stdscr.clear()
        
        text_height, input_height, status_height, width = self.get_dimensions()
        
        # Draw main areas
        self.draw_text_area(text_height, width)
        self.draw_input_area(text_height, input_height, width)
        
        # Draw status area if present
        if status_height > 0:
            status_y = text_height + input_height
            self.draw_status_area(status_y, width)
        
        # Draw overlays
        if self.mode == InputMode.MENU:
            self.draw_menu()
        elif self.mode == InputMode.ALERT:
            self.draw_alert()
            
        self.stdscr.refresh()
        
    def run(self):
        """Main UI loop"""
        def main(stdscr):
            self.init_curses(stdscr)
            
            while self.running:
                self.refresh()
                
                # Get input (non-blocking with timeout)
                key = self.stdscr.getch()
                if key != -1:
                    self.handle_input(key)
                    
        curses.wrapper(main)
        
    def stop(self):
        """Stop the UI"""
        self.running = False