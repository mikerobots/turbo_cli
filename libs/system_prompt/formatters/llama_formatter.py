"""
Llama System Formatter - Text format for Llama models
"""

from typing import List
from .base import SystemFormatter


class LlamaSystemFormatter(SystemFormatter):
    """
    Formatter for Llama models using text format
    """

    def format_tools(self, tool_tags: List[str]) -> str:
        """
        Format tools in Llama text format

        Args:
            tool_tags: List of tags to filter tools

        Returns:
            Text formatted tools string
        """
        if not self.tools_manager:
            return ""

        return self.tools_manager.to_llama_format(tags=tool_tags)

    def get_tool_instructions(self) -> str:
        """
        Get Llama-specific tool usage instructions

        Returns:
            Instructions for using tools in Llama format
        """
        return """## Available Tools

You have access to the following tools to help with your tasks:

To use a tool, format your request as:
TOOL: tool_name
PARAMS:
  param1: value1
  param2: value2
END

Wait for the tool result before continuing with your response.

Tools available:"""