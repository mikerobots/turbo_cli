"""
Terminal UI Library

A modular, component-based terminal UI library for building
interactive command-line applications.

Quick Start:
    from libs.ui.api import create_ui, show_menu, SimpleUI

    # Create a simple UI application
    ui = SimpleUI("My App")

    def app(controller):
        controller.add_message("System", "Welcome!")
        controller.on_input = lambda text: controller.add_message("User", text)

    ui.run(app)

For more control:
    import curses
    from libs.ui.api import UIBuilder

    def main(stdscr):
        ui = UIBuilder(stdscr) \\
            .with_header("My App") \\
            .with_footer("ESC to quit") \\
            .with_message_list() \\
            .with_input("> ") \\
            .build()

        ui.run()

    curses.wrapper(main)
"""

# Import main API
from .api import (
    # Main classes
    UIController,
    UIBuilder,
    SimpleUI,

    # Factory functions
    create_ui,
    show_menu,
    show_text,

    # Components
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

    # Utilities
    Alignment,
    Colors,
    init_colors,
)

# Import widgets
from .widgets import (
    Spinner as SpinnerWidget,
    StatusBuilder,
    ContextDisplay,
    WelcomeMessage,
    ProgressIndicator,
    SymbolSets,
    FormatUtils,
)

# Version info
__version__ = "2.0.0"
__author__ = "Terminal UI Library"

__all__ = [
    # Main API
    'UIController',
    'UIBuilder',
    'SimpleUI',
    'create_ui',
    'show_menu',
    'show_text',

    # Components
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

    # Widgets
    'SpinnerWidget',
    'StatusBuilder',
    'ContextDisplay',
    'WelcomeMessage',
    'ProgressIndicator',
    'SymbolSets',
    'FormatUtils',

    # Utilities
    'Alignment',
    'Colors',
    'init_colors',
]