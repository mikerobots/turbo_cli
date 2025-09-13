"""
Qwen System Formatter - XML format for Qwen models
"""

from typing import List
from .base import SystemFormatter


class QwenSystemFormatter(SystemFormatter):
    """
    Formatter for Qwen models using XML format
    """

    def format_tools(self, tool_tags: List[str]) -> str:
        """
        Format tools in Qwen XML format

        Args:
            tool_tags: List of tags to filter tools

        Returns:
            XML formatted tools string
        """
        if not self.tools_manager:
            return ""

        return self.tools_manager.to_qwen_format(tags=tool_tags)

    def get_tool_instructions(self) -> str:
        """
        Get Qwen-specific tool usage instructions

        Returns:
            Instructions for using tools in Qwen format
        """
        return """## Available Tools

You have access to the following tools. Use them when needed to help answer questions or complete tasks.

To use a tool, wrap your tool calls in <tool_call> tags with the function name and parameters:

<tool_call>
{"function": "tool_name", "parameters": {"param1": "value1", "param2": "value2"}}
</tool_call>

You can make multiple tool calls in sequence if needed. After receiving tool results, incorporate them into your response."""