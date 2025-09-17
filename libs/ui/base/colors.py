"""
Color Management for Terminal UI

Handles color initialization and management for curses-based UI.
"""

import curses
from typing import Dict


class Colors:
    """Standard color pairs for the terminal UI."""

    # Color pair IDs
    DEFAULT = 1
    USER = 2
    ASSISTANT = 3
    SYSTEM = 4
    ERROR = 5
    SUCCESS = 6
    WARNING = 7
    INFO = 8
    HEADER = 9
    FOOTER = 10
    SELECTED = 11
    HIGHLIGHT = 12
    DIM = 13
    TOOL = 14
    STATUS = 15

    # Extended colors for 256-color terminals
    PERIWINKLE = 16
    SOFT_BLUE = 17
    SOFT_GREEN = 18
    SOFT_YELLOW = 19
    SOFT_RED = 20


def init_colors():
    """
    Initialize color pairs for curses.

    Automatically detects terminal capabilities and sets up
    appropriate color schemes.
    """
    curses.start_color()

    # Try to use default terminal colors
    if hasattr(curses, 'use_default_colors'):
        try:
            curses.use_default_colors()
            bg = -1
        except:
            bg = curses.COLOR_BLACK
    else:
        bg = curses.COLOR_BLACK

    # Basic color pairs
    curses.init_pair(Colors.DEFAULT, curses.COLOR_WHITE, bg)
    curses.init_pair(Colors.USER, curses.COLOR_CYAN, bg)
    curses.init_pair(Colors.ASSISTANT, curses.COLOR_GREEN, bg)
    curses.init_pair(Colors.SYSTEM, curses.COLOR_YELLOW, bg)
    curses.init_pair(Colors.ERROR, curses.COLOR_RED, bg)
    curses.init_pair(Colors.SUCCESS, curses.COLOR_GREEN, bg)
    curses.init_pair(Colors.WARNING, curses.COLOR_YELLOW, bg)
    curses.init_pair(Colors.INFO, curses.COLOR_BLUE, bg)
    curses.init_pair(Colors.HEADER, curses.COLOR_BLUE, bg)
    curses.init_pair(Colors.FOOTER, curses.COLOR_BLUE, bg)
    curses.init_pair(Colors.SELECTED, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(Colors.HIGHLIGHT, curses.COLOR_WHITE, curses.COLOR_BLUE)
    curses.init_pair(Colors.DIM, curses.COLOR_WHITE, bg)
    curses.init_pair(Colors.TOOL, curses.COLOR_MAGENTA, bg)
    curses.init_pair(Colors.STATUS, curses.COLOR_CYAN, bg)

    # Extended colors for 256-color terminals
    if curses.COLORS >= 256:
        # Periwinkle (light blue-purple)
        curses.init_pair(Colors.PERIWINKLE, 147, bg)
        # Soft colors for better readability
        curses.init_pair(Colors.SOFT_BLUE, 75, bg)
        curses.init_pair(Colors.SOFT_GREEN, 77, bg)
        curses.init_pair(Colors.SOFT_YELLOW, 229, bg)
        curses.init_pair(Colors.SOFT_RED, 210, bg)


def get_color_pair(name: str) -> int:
    """
    Get a color pair by name.

    Args:
        name: Color name (e.g., 'user', 'assistant', 'error')

    Returns:
        Color pair ID for curses
    """
    color_map = {
        'default': Colors.DEFAULT,
        'user': Colors.USER,
        'assistant': Colors.ASSISTANT,
        'system': Colors.SYSTEM,
        'error': Colors.ERROR,
        'success': Colors.SUCCESS,
        'warning': Colors.WARNING,
        'info': Colors.INFO,
        'header': Colors.HEADER,
        'footer': Colors.FOOTER,
        'selected': Colors.SELECTED,
        'highlight': Colors.HIGHLIGHT,
        'dim': Colors.DIM,
        'tool': Colors.TOOL,
        'status': Colors.STATUS,
    }

    return color_map.get(name.lower(), Colors.DEFAULT)