"""
Response Parser Package

Provides response parsing for different LLM formats, separating text from tool calls.
"""

from .api import (
    Response,
    ToolCall,
    is_tool_response,
    parse_response,
    extract_tool_calls
)

__version__ = '1.0.0'

__all__ = [
    'Response',
    'ToolCall',
    'is_tool_response',
    'parse_response',
    'extract_tool_calls'
]