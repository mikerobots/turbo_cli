"""
Terminal UI Module for AI Chat Applications

A modular, extensible terminal UI system with clear API boundaries.
"""

from .api import UIController, UIConfig, MessageType, StatusType, UIEventHandler
from .core import TerminalUI
from .components import TextBuffer, InputBox, SelectionMenu, AlertDialog

__all__ = [
    'UIController',
    'UIConfig', 
    'MessageType',
    'StatusType',
    'UIEventHandler',
    'TerminalUI',
    'TextBuffer',
    'InputBox',
    'SelectionMenu',
    'AlertDialog'
]

__version__ = '1.0.0'