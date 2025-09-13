"""
Anthropic System Formatter - JSON format for Claude models
"""

import json
from typing import List
from .base import SystemFormatter


class AnthropicSystemFormatter(SystemFormatter):
    """
    Formatter for Anthropic/Claude models using tool use format
    """

    def format_tools(self, tool_tags: List[str]) -> str:
        """
        Format tools in Anthropic tool use format

        Args:
            tool_tags: List of tags to filter tools

        Returns:
            JSON formatted tools string
        """
        if not self.tools_manager:
            return ""

        tools = self.tools_manager.to_anthropic_format(tags=tool_tags)
        return json.dumps(tools, indent=2)

    def get_tool_instructions(self) -> str:
        """
        Get Anthropic-specific tool usage instructions

        Returns:
            Instructions for using tools in Anthropic format
        """
        return """## Tools

You have access to a set of tools to help you answer questions and complete tasks. Each tool has a specific purpose and set of parameters.

To use a tool:
1. Decide which tool is appropriate for the task
2. Provide the required parameters
3. Wait for the tool result
4. Use the result to inform your response

Available tools:"""