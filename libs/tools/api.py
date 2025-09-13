"""
Tools System API - Core interface for tool management and execution

Simple, clean API for managing and executing tools with multi-LLM support.
"""

from pathlib import Path
from typing import Optional, List, Dict, Any, Union

from .base import ToolsManager, Tool, Parameter


# Re-export core classes
__all__ = [
    'ToolsManager',
    'Tool',
    'Parameter',
    'execute_tool',
    'list_tools',
    'format_tools',
    'parse_tool_call'
]


async def execute_tool(
    tool_name: str,
    parameters: Dict[str, Any],
    manager: Optional[ToolsManager] = None
) -> Any:
    """
    Execute a tool with given parameters

    Args:
        tool_name: Name of the tool to execute
        parameters: Parameters for the tool
        manager: Optional ToolsManager instance (creates one if not provided)

    Returns:
        Tool execution result

    Example:
        >>> result = await execute_tool('calculate', {'expression': '2 + 2'})
        >>> print(result)  # {'result': 4, ...}
    """
    if manager is None:
        manager = ToolsManager()

    return await manager.execute_tool(tool_name, parameters)


def list_tools(
    tags: Optional[List[str]] = None,
    manager: Optional[ToolsManager] = None
) -> List[str]:
    """
    List available tools, optionally filtered by tags

    Args:
        tags: Optional list of tags to filter tools
        manager: Optional ToolsManager instance

    Returns:
        List of tool names

    Example:
        >>> tools = list_tools(tags=['developer'])
        >>> print(tools)  # ['run_shell_command', 'write_file', ...]
    """
    if manager is None:
        manager = ToolsManager()

    return manager.list_tools(tags=tags)


def format_tools(
    format_type: str = 'qwen',
    tool_names: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
    manager: Optional[ToolsManager] = None
) -> Union[str, List[Dict], Dict]:
    """
    Format tools for a specific LLM backend

    Args:
        format_type: Target format ('qwen', 'openai', 'anthropic', 'llama')
        tool_names: Specific tools to format (uses all if None)
        tags: Filter tools by tags
        manager: Optional ToolsManager instance

    Returns:
        Formatted tools (string for qwen/llama, list for openai/anthropic)

    Examples:
        >>> # Get all base tools in OpenAI format
        >>> tools = format_tools('openai', tags=['base'])

        >>> # Get specific tool in Qwen format
        >>> xml = format_tools('qwen', tool_names=['calculate'])
    """
    if manager is None:
        manager = ToolsManager(format_type=format_type)

    return manager.format_tools(
        tool_names=tool_names,
        format_type=format_type,
        tags=tags
    )


def parse_tool_call(
    response: str,
    format_type: str = 'qwen',
    manager: Optional[ToolsManager] = None
) -> Optional[Dict[str, Any]]:
    """
    Parse a tool call from an LLM response

    Args:
        response: LLM response text
        format_type: Format to parse ('qwen', 'openai', 'anthropic', 'llama')
        manager: Optional ToolsManager instance

    Returns:
        Parsed tool call with 'function' and 'parameters' keys, or None

    Example:
        >>> response = '<tool_call>{"function": "calculate", "parameters": {"expression": "2+2"}}</tool_call>'
        >>> tool_call = parse_tool_call(response, 'qwen')
        >>> print(tool_call)  # {'function': 'calculate', 'parameters': {'expression': '2+2'}}
    """
    if manager is None:
        manager = ToolsManager(format_type=format_type)

    return manager.parse_tool_call(response, format_type=format_type)