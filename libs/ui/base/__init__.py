"""
UI Base Components Module

Core components and utilities for the terminal UI library.
"""

from .components import (
    Component,
    TextDisplay,
    InputField,
    MultilineInputField,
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
    Color
)

from .colors import Colors, init_colors

from .controller import UIController

__all__ = [
    # Base class
    'Component',

    # Components
    'TextDisplay',
    'InputField',
    'MultilineInputField',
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
    'Color',
    'Colors',
    'init_colors',

    # Controller
    'UIController'
]