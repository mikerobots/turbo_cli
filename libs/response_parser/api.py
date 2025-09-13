"""
Response Parser API - Core interface for parsing LLM responses

Simple, clean API for checking and parsing LLM responses with tool calls.
"""

from typing import List
from libs.common_types import Response, ToolCall
from .parsers import get_parser


__all__ = [
    'Response',
    'ToolCall',
    'is_tool_response',
    'parse_response',
    'extract_tool_calls'
]


def is_tool_response(
    response: str,
    format_type: str = 'qwen'
) -> bool:
    """
    Check if a response contains tool calls

    Args:
        response: LLM response text (can be partial)
        format_type: Format type ('qwen', 'openai', 'anthropic', etc.)

    Returns:
        True if response contains tool call markers

    Example:
        >>> response = "Let me calculate. <tool_call>{..."
        >>> is_tool_response(response, 'qwen')  # True
    """
    if not response:
        return False

    parser = get_parser(format_type)
    return parser.is_tool_response(response)


def parse_response(
    response: str,
    format_type: str = 'qwen'
) -> Response:
    """
    Parse an LLM response into text and tool calls

    Args:
        response: Complete LLM response
        format_type: Format type ('qwen', 'openai', 'anthropic', etc.)

    Returns:
        Response object with separated text and tool calls

    Example:
        >>> response = "I'll calculate. <tool_call>{'function': 'calc', 'parameters': {}}</tool_call>"
        >>> parsed = parse_response(response, 'qwen')
        >>> print(parsed.text)  # "I'll calculate."
        >>> print(parsed.tool_calls)  # [ToolCall(function='calc', params=[])]
    """
    parser = get_parser(format_type)
    return parser.parse(response)


def extract_tool_calls(
    response: str,
    format_type: str = 'qwen'
) -> List[ToolCall]:
    """
    Extract just the tool calls from a response

    Args:
        response: LLM response
        format_type: Format type ('qwen', 'openai', 'anthropic', etc.)

    Returns:
        List of ToolCall objects

    Example:
        >>> response = "<tool_call>{'function': 'calc', 'parameters': {'x': 1}}</tool_call>"
        >>> tools = extract_tool_calls(response, 'qwen')
        >>> print(tools[0].function)  # 'calc'
        >>> print(tools[0].parameters)  # {'x': 1}
    """
    parser = get_parser(format_type)
    return parser.extract_tool_calls(response)