"""
Base Response Parser class for different LLM formats
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from libs.common_types import Response, ToolCall


class ResponseParser(ABC):
    """
    Abstract base class for response parsers
    """

    def __init__(self):
        """Initialize the parser"""
        self.format_type = self.get_format_type()

    @abstractmethod
    def get_format_type(self) -> str:
        """
        Get the format type this parser handles

        Returns:
            Format type string (e.g., 'qwen', 'openai', 'anthropic')
        """
        pass

    @abstractmethod
    def is_tool_response(self, response: str) -> bool:
        """
        Check if the response contains tool calls

        Args:
            response: The LLM response text (can be partial)

        Returns:
            True if response contains tool call markers
        """
        pass

    @abstractmethod
    def parse(self, response_text: str) -> Response:
        """
        Parse the response into text and tool calls

        Args:
            response_text: The complete LLM response

        Returns:
            Response object containing separated text and tool calls
        """
        pass

    @abstractmethod
    def extract_tool_calls(self, response_text: str) -> List[ToolCall]:
        """
        Extract just the tool calls from the response

        Args:
            response_text: The LLM response

        Returns:
            List of ToolCall objects
        """
        pass

    def validate_tool_call(self, tool_call: Dict[str, Any]) -> bool:
        """
        Validate that a tool call has the required structure

        Args:
            tool_call: Dictionary representing a tool call

        Returns:
            True if valid, False otherwise
        """
        return (
            isinstance(tool_call, dict) and
            'function' in tool_call and
            isinstance(tool_call.get('parameters'), dict)
        )