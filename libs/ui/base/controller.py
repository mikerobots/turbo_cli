"""
UI Controller

Main controller that manages the UI components and event handling.
"""

import curses
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass
from enum import Enum

from .components import (
    Component,
    TextDisplay,
    InputField,
    MultilineInputField,
    StatusBar,
    MessageList,
    SelectionDialog,
    Alignment
)
from .colors import Colors, init_colors


class UIMode(Enum):
    """UI operation modes."""
    NORMAL = "normal"
    DIALOG = "dialog"
    MENU = "menu"


@dataclass
class Layout:
    """Layout configuration for UI components."""
    header_height: int = 1
    footer_height: int = 2
    input_height: int = 1
    min_message_height: int = 10


class UIController:
    """
    Main UI controller that manages components and handles events.

    This controller provides a high-level interface for building
    terminal applications with multiple UI components.
    """

    def __init__(self, stdscr=None):
        """
        Initialize the UI controller.

        Args:
            stdscr: Curses screen object (optional, can be set later)
        """
        self.stdscr = stdscr
        self.layout = Layout()
        self.mode = UIMode.NORMAL
        self.running = False

        # Components
        self.header: Optional[StatusBar] = None
        self.messages: Optional[MessageList] = None
        self.input: Optional[InputField] = None
        self.footer: Optional[StatusBar] = None
        self.dialog: Optional[SelectionDialog] = None

        # Windows
        self.header_win = None
        self.message_win = None
        self.input_win = None
        self.footer_win = None
        self.dialog_win = None

        # Callbacks
        self.on_input: Optional[Callable[[str], None]] = None
        self.on_command: Optional[Callable[[str], None]] = None
        self.on_escape: Optional[Callable[[], None]] = None
        self.on_quit: Optional[Callable[[], bool]] = None

    def initialize(self, stdscr=None, multiline_input: bool = False, input_max_lines: int = 5):
        """
        Initialize the UI with curses.

        Args:
            stdscr: Curses screen object (if not provided in __init__)
            multiline_input: Whether to use multiline input field
            input_max_lines: Maximum visible lines for multiline input
        """
        if stdscr:
            self.stdscr = stdscr

        if not self.stdscr:
            raise ValueError("No screen object provided")

        # Initialize curses settings
        curses.curs_set(1)  # Show cursor
        self.stdscr.keypad(True)  # Enable special keys
        init_colors()

        # Adjust layout for multiline input
        if multiline_input:
            self.layout.input_height = input_max_lines

        # Create layout
        self._create_layout()

        # Initialize components
        self._init_components(multiline_input, input_max_lines)

        self.running = True

    def _create_layout(self):
        """Create the window layout."""
        height, width = self.stdscr.getmaxyx()

        # Calculate positions
        header_y = 0
        message_y = self.layout.header_height
        message_height = height - self.layout.header_height - self.layout.input_height - self.layout.footer_height
        input_y = height - self.layout.footer_height - self.layout.input_height
        footer_y = height - self.layout.footer_height

        # Create windows
        self.header_win = curses.newwin(self.layout.header_height, width, header_y, 0)
        self.message_win = curses.newwin(message_height, width, message_y, 0)
        self.input_win = curses.newwin(self.layout.input_height, width, input_y, 0)
        self.footer_win = curses.newwin(self.layout.footer_height, width, footer_y, 0)

    def _init_components(self, multiline_input: bool = False, input_max_lines: int = 5):
        """Initialize UI components.

        Args:
            multiline_input: Whether to use multiline input field
            input_max_lines: Maximum visible lines for multiline input
        """
        self.header = StatusBar(self.header_win)
        self.messages = MessageList(self.message_win)

        # Create appropriate input field
        if multiline_input:
            self.input = MultilineInputField(self.input_win, "> ", input_max_lines)
        else:
            self.input = InputField(self.input_win, "> ")

        self.footer = StatusBar(self.footer_win)

        # Set up input callback
        self.input.on_submit = self._handle_input

    def _handle_input(self, text: str):
        """
        Handle input from the user.

        Args:
            text: Input text from user
        """
        if not text:
            return

        # Check for commands
        if text.startswith('/'):
            if self.on_command:
                self.on_command(text)
        else:
            if self.on_input:
                self.on_input(text)

    def set_header(self, text: str, color: str = "default"):
        """
        Set the header text.

        Args:
            text: Header text
            color: Color name
        """
        if self.header:
            from .colors import get_color_pair
            self.header.set_text(text, Alignment.CENTER, get_color_pair(color))

    def set_footer(self, text: str, color: str = "default"):
        """
        Set the footer text.

        Args:
            text: Footer text
            color: Color name
        """
        if self.footer:
            from .colors import get_color_pair
            self.footer.set_text(text, Alignment.CENTER, get_color_pair(color))

    def add_message(self, sender: str, text: str, color: str = "default"):
        """
        Add a message to the message list.

        Args:
            sender: Message sender
            text: Message text
            color: Color name
        """
        if self.messages:
            from .colors import get_color_pair
            self.messages.add_message(sender, text, get_color_pair(color))

    def show_dialog(self, title: str, options: List[str], callback: Callable[[str, int], None]):
        """
        Show a selection dialog.

        Args:
            title: Dialog title
            options: List of options
            callback: Callback function when option is selected
        """
        height, width = self.stdscr.getmaxyx()
        dialog_height = min(20, height - 4)
        dialog_width = min(60, width - 10)
        dialog_y = (height - dialog_height) // 2
        dialog_x = (width - dialog_width) // 2

        self.dialog_win = curses.newwin(dialog_height, dialog_width, dialog_y, dialog_x)
        self.dialog = SelectionDialog(self.dialog_win, title)
        self.dialog.set_options(options)
        self.dialog.on_select = callback
        self.dialog.on_cancel = self._close_dialog
        self.mode = UIMode.DIALOG

    def _close_dialog(self):
        """Close the current dialog."""
        self.dialog = None
        self.dialog_win = None
        self.mode = UIMode.NORMAL

    def draw(self):
        """Draw all UI components."""
        # Clear and refresh main screen first
        self.stdscr.refresh()

        # Draw main components
        if self.header:
            self.header.draw()
        if self.messages:
            self.messages.draw()
        if self.input:
            self.input.draw()
        if self.footer:
            self.footer.draw()

        # Draw dialog if active
        if self.mode == UIMode.DIALOG and self.dialog:
            self.dialog.draw()

        # Final refresh
        self.stdscr.refresh()

    def handle_key(self, key: int) -> bool:
        """
        Handle keyboard input.

        Args:
            key: Key code from getch()

        Returns:
            True if key was handled
        """
        # Handle dialog mode
        if self.mode == UIMode.DIALOG and self.dialog:
            return self.dialog.handle_key(key)

        # ESC key
        if key == 27:
            if self.on_escape:
                self.on_escape()
            return True

        # Ctrl+C
        if key == 3:
            if self.on_quit:
                self.running = not self.on_quit()
            else:
                self.running = False
            return True

        # Handle scrolling keys directly here for message list
        if self.messages:
            if key == curses.KEY_UP:
                self.messages.scroll_up(1)
                self.messages.draw()
                return True
            elif key == curses.KEY_DOWN:
                self.messages.scroll_down(1)
                self.messages.draw()
                return True
            elif key == curses.KEY_PPAGE:  # Page Up
                self.messages.scroll_up(1)
                self.messages.draw()
                return True
            elif key == curses.KEY_NPAGE:  # Page Down
                self.messages.scroll_down(1)
                self.messages.draw()
                return True
            elif key == curses.KEY_HOME:
                self.messages.scroll_pos = 0
                self.messages.auto_scroll = False
                self.messages.draw()
                return True
            elif key == curses.KEY_END:
                self.messages.scroll_to_bottom()
                self.messages.auto_scroll = True
                self.messages.draw()
                return True

        # Try input field
        if self.input and self.input.handle_key(key):
            return True

        return False

    def run(self):
        """
        Run the main UI loop.

        This is a blocking call that handles input and drawing.
        """
        if not self.stdscr:
            raise ValueError("UI not initialized")

        # Initial draw
        self.draw()

        # Main loop
        while self.running:
            try:
                key = self.stdscr.getch()
                self.handle_key(key)
                self.draw()
            except KeyboardInterrupt:
                if self.on_quit:
                    self.running = not self.on_quit()
                else:
                    self.running = False
            except Exception as e:
                # Log error and continue
                self.add_message("System", f"Error: {e}", "error")

    def cleanup(self):
        """Clean up UI resources."""
        self.running = False
        if self.stdscr:
            self.stdscr.clear()
            self.stdscr.refresh()