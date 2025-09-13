"""
Base System Formatter class
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Any


class SystemFormatter(ABC):
    """
    Abstract base class for system prompt formatters
    """

    def __init__(self, tools_manager: Optional[Any] = None):
        """
        Initialize the formatter

        Args:
            tools_manager: Instance of ToolsManager for tool formatting
        """
        self.tools_manager = tools_manager

    @abstractmethod
    def format_tools(self, tool_tags: List[str]) -> str:
        """
        Format tools for inclusion in system prompt

        Args:
            tool_tags: List of tags to filter tools

        Returns:
            Formatted tools string for this LLM format
        """
        pass

    @abstractmethod
    def get_tool_instructions(self) -> str:
        """
        Get instructions for how to use tools in this format

        Returns:
            Instructions string
        """
        pass

    def format_tools_section(self, tool_tags: List[str]) -> str:
        """
        Format complete tools section with instructions

        Args:
            tool_tags: List of tags to filter tools

        Returns:
            Complete tools section for system prompt
        """
        tools_formatted = self.format_tools(tool_tags)
        if not tools_formatted:
            return ""

        instructions = self.get_tool_instructions()
        return f"{instructions}\n\n{tools_formatted}"