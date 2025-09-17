"""
Terminal UI Library API

High-level API for creating terminal-based user interfaces.

Example Usage:
    import curses
    from libs.ui.api import create_ui, UIBuilder

    def main(stdscr):
        # Create UI using builder
        ui = UIBuilder(stdscr) \
            .with_header("My Application") \
            .with_footer("Press ESC to quit") \
            .with_message_list() \
            .with_input("> ") \
            .build()

        # Set callbacks
        ui.on_input = lambda text: ui.add_message("User", text, "user")

        # Run UI
        ui.run()

    curses.wrapper(main)
"""

import curses
from typing import Optional, Callable, List, Dict, Any

from .base import (
    UIController,
    Component,
    TextDisplay,
    InputField,
    StatusBar,
    SelectionDialog,
    MessageList,
    ProgressBar,
    TabBar,
    CheckboxList,
    Spinner,
    TodoList,
    ToolCallDisplay,
    Alignment,
    Colors,
    init_colors
)


def create_ui(stdscr) -> UIController:
    """
    Create a basic UI controller.

    Args:
        stdscr: Curses screen object

    Returns:
        Initialized UIController

    Example:
        ui = create_ui(stdscr)
        ui.set_header("My App")
        ui.add_message("System", "Welcome!")
        ui.run()
    """
    controller = UIController(stdscr)
    controller.initialize()
    return controller


class UIBuilder:
    """
    Builder pattern for creating customized UI configurations.

    Provides a fluent interface for setting up UI components.
    """

    def __init__(self, stdscr):
        """
        Initialize UI builder.

        Args:
            stdscr: Curses screen object
        """
        self.stdscr = stdscr
        self.controller = UIController(stdscr)
        self._header_text = ""
        self._header_color = "default"
        self._footer_text = ""
        self._footer_color = "default"
        self._input_prompt = "> "
        self._has_messages = False

    def with_header(self, text: str, color: str = "header") -> 'UIBuilder':
        """
        Add a header to the UI.

        Args:
            text: Header text
            color: Color name

        Returns:
            Self for chaining
        """
        self._header_text = text
        self._header_color = color
        return self

    def with_footer(self, text: str, color: str = "footer") -> 'UIBuilder':
        """
        Add a footer to the UI.

        Args:
            text: Footer text
            color: Color name

        Returns:
            Self for chaining
        """
        self._footer_text = text
        self._footer_color = color
        return self

    def with_input(self, prompt: str = "> ") -> 'UIBuilder':
        """
        Add an input field to the UI.

        Args:
            prompt: Input prompt

        Returns:
            Self for chaining
        """
        self._input_prompt = prompt
        self._multiline_input = False
        return self

    def with_multiline_input(self, prompt: str = "> ", max_lines: int = 5) -> 'UIBuilder':
        """
        Add a multiline input field to the UI.

        Args:
            prompt: Input prompt
            max_lines: Maximum visible lines for the input field

        Returns:
            Self for chaining
        """
        self._input_prompt = prompt
        self._multiline_input = True
        self._input_max_lines = max_lines
        return self

    def with_message_list(self) -> 'UIBuilder':
        """
        Add a message list to the UI.

        Returns:
            Self for chaining
        """
        self._has_messages = True
        return self

    def build(self) -> UIController:
        """
        Build and return the configured UI controller.

        Returns:
            Configured UIController
        """
        # Initialize with multiline support if requested
        if hasattr(self, '_multiline_input') and self._multiline_input:
            max_lines = getattr(self, '_input_max_lines', 5)
            self.controller.initialize(multiline_input=True, input_max_lines=max_lines)
        else:
            self.controller.initialize()

        # Set initial values
        if self._header_text:
            self.controller.set_header(self._header_text, self._header_color)

        if self._footer_text:
            self.controller.set_footer(self._footer_text, self._footer_color)

        return self.controller


class SimpleUI:
    """
    Simplified UI wrapper for common use cases.

    Provides an even simpler interface for basic terminal applications.
    """

    def __init__(self, title: str = "Terminal Application"):
        """
        Initialize simple UI.

        Args:
            title: Application title
        """
        self.title = title
        self.controller: Optional[UIController] = None

    def run(self, main_func: Callable[[UIController], None]):
        """
        Run the UI with a main function.

        Args:
            main_func: Function that receives the UI controller

        Example:
            ui = SimpleUI("My App")

            def app(controller):
                controller.add_message("System", "Welcome!")
                controller.on_input = lambda text: print(f"Got: {text}")

            ui.run(app)
        """
        def wrapper(stdscr):
            self.controller = create_ui(stdscr)
            self.controller.set_header(self.title)
            self.controller.set_footer("ESC: Menu | Ctrl+C: Quit")

            # Run user's main function
            main_func(self.controller)

            # Run UI loop
            self.controller.run()

        curses.wrapper(wrapper)


# Convenience functions

def show_menu(title: str, options: List[str]) -> Optional[str]:
    """
    Show a menu and return the selected option.

    Args:
        title: Menu title
        options: List of options

    Returns:
        Selected option or None if cancelled

    Example:
        choice = show_menu("Select Action", ["New", "Open", "Save", "Quit"])
        if choice == "Quit":
            exit()
    """
    selected = None

    def menu_wrapper(stdscr):
        nonlocal selected

        # Create minimal UI just for menu
        ui = UIController(stdscr)
        ui.initialize()

        # Create dialog
        height, width = stdscr.getmaxyx()
        dialog_height = min(20, height - 4)
        dialog_width = min(60, width - 10)
        dialog_y = (height - dialog_height) // 2
        dialog_x = (width - dialog_width) // 2

        dialog_win = curses.newwin(dialog_height, dialog_width, dialog_y, dialog_x)
        dialog = SelectionDialog(dialog_win, title)
        dialog.set_options(options)

        def on_select(option: str, index: int):
            nonlocal selected
            selected = option
            ui.running = False

        def on_cancel():
            ui.running = False

        dialog.on_select = on_select
        dialog.on_cancel = on_cancel

        # Draw and handle input
        stdscr.refresh()
        dialog.draw()
        stdscr.refresh()

        ui.running = True
        while ui.running:
            key = stdscr.getch()
            dialog.handle_key(key)
            dialog.draw()

    curses.wrapper(menu_wrapper)
    return selected


def show_text(title: str, text: str):
    """
    Show text in a scrollable viewer.

    Args:
        title: Window title
        text: Text to display

    Example:
        show_text("README", readme_content)
    """
    def text_wrapper(stdscr):
        # Setup
        curses.curs_set(0)
        init_colors()

        height, width = stdscr.getmaxyx()

        # Create windows
        header_win = curses.newwin(2, width, 0, 0)
        text_win = curses.newwin(height - 3, width, 2, 0)
        footer_win = curses.newwin(1, width, height - 1, 0)

        # Create components
        header = StatusBar(header_win)
        display = TextDisplay(text_win)
        footer = StatusBar(footer_win)

        # Set content
        header.set_text(title, Alignment.CENTER, Colors.HEADER)
        footer.set_text("↑/↓: Scroll | Q: Quit", Alignment.CENTER, Colors.FOOTER)

        # Add text lines
        for line in text.split('\n'):
            display.add_line(line)

        # Initial draw
        stdscr.refresh()
        header.draw()
        display.draw()
        footer.draw()
        stdscr.refresh()

        # Main loop
        while True:
            key = stdscr.getch()

            if key == ord('q') or key == ord('Q') or key == 27:  # q, Q, or ESC
                break

            display.handle_key(key)
            display.draw()

    curses.wrapper(text_wrapper)


# Export main classes and functions
__all__ = [
    # Main classes
    'UIController',
    'UIBuilder',
    'SimpleUI',

    # Factory functions
    'create_ui',
    'show_menu',
    'show_text',

    # Components (re-exported from base)
    'Component',
    'TextDisplay',
    'InputField',
    'StatusBar',
    'SelectionDialog',
    'MessageList',
    'ProgressBar',
    'TabBar',
    'CheckboxList',
    'Spinner',
    'TodoList',
    'ToolCallDisplay',

    # Utilities
    'Alignment',
    'Colors',
    'init_colors',
]