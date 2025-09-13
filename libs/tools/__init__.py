"""
Tools package for managing and formatting tool definitions.

Follows the API + Base pattern for clean separation of public interface
and implementation details.
"""

from .api import (
    ToolsManager,
    Tool,
    Parameter,
    execute_tool,
    list_tools,
    format_tools,
    parse_tool_call
)

__all__ = [
    'ToolsManager',
    'Tool',
    'Parameter',
    'execute_tool',
    'list_tools',
    'format_tools',
    'parse_tool_call'
]