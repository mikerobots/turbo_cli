"""
OpenAI System Formatter - JSON format for OpenAI models
"""

import json
from typing import List
from .base import SystemFormatter


class OpenAISystemFormatter(SystemFormatter):
    """
    Formatter for OpenAI models using function calling format
    """

    def format_tools(self, tool_tags: List[str]) -> str:
        """
        Format tools in OpenAI function calling format

        Args:
            tool_tags: List of tags to filter tools

        Returns:
            JSON formatted tools string
        """
        if not self.tools_manager:
            return ""

        tools = self.tools_manager.to_openai_format(tags=tool_tags)
        return json.dumps(tools, indent=2)

    def get_tool_instructions(self) -> str:
        """
        Get OpenAI-specific tool usage instructions

        Returns:
            Instructions for using tools in OpenAI format
        """
        return """## Functions

You have access to the following functions. Use them when needed to help answer questions or complete tasks.

When you need to call a function, use the function calling format:
- Specify the function name
- Provide arguments as a JSON object
- Wait for the function result before continuing

Available functions:"""