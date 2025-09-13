"""
Response types shared across the system

This module defines common response-related types used throughout the application.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    """
    Represents a single tool call extracted from an LLM response

    Attributes:
        function: The name of the tool/function to call
        parameters: Dictionary of parameters to pass to the tool
        raw: Optional raw string representation of the tool call
    """
    function: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    raw: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'function': self.function,
            'parameters': self.parameters
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ToolCall':
        """Create ToolCall from dictionary"""
        return cls(
            function=data.get('function', ''),
            parameters=data.get('parameters', {}),
            raw=data.get('raw')
        )

    def __repr__(self) -> str:
        return f"ToolCall(function='{self.function}', params={list(self.parameters.keys())})"


class Response:
    """
    Represents a complete LLM response with optional tool calls

    This class encapsulates both the text response and any tool calls
    that were extracted from it.

    Attributes:
        text: The narrative text response (without tool call markup)
        tool_calls: List of ToolCall objects extracted from the response
        raw_response: The original, unprocessed response string
    """

    def __init__(
        self,
        text: str = "",
        tool_calls: Optional[List[ToolCall]] = None,
        raw_response: str = ""
    ):
        """
        Initialize a Response

        Args:
            text: The cleaned narrative text
            tool_calls: List of ToolCall objects
            raw_response: The original response string
        """
        self.text = text
        self.tool_calls = tool_calls or []
        self.raw_response = raw_response or text

    @property
    def has_tool_calls(self) -> bool:
        """Check if this response contains any tool calls"""
        return len(self.tool_calls) > 0

    @property
    def is_tool_only(self) -> bool:
        """Check if this response only contains tool calls (no narrative text)"""
        return self.has_tool_calls and not self.text.strip()

    @property
    def is_text_only(self) -> bool:
        """Check if this response only contains text (no tool calls)"""
        return not self.has_tool_calls and bool(self.text.strip())

    def add_tool_call(self, tool_call: ToolCall) -> None:
        """Add a tool call to this response"""
        self.tool_calls.append(tool_call)

    def get_tool_calls_as_dicts(self) -> List[Dict[str, Any]]:
        """Get all tool calls as a list of dictionaries"""
        return [tc.to_dict() for tc in self.tool_calls]

    def get_tool_names(self) -> List[str]:
        """Get a list of all tool function names"""
        return [tc.function for tc in self.tool_calls]

    def get_tool_by_name(self, function_name: str) -> Optional[ToolCall]:
        """Get the first tool call with the specified function name"""
        for tc in self.tool_calls:
            if tc.function == function_name:
                return tc
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert the response to a dictionary"""
        return {
            'text': self.text,
            'tool_calls': self.get_tool_calls_as_dicts(),
            'raw_response': self.raw_response,
            'has_tool_calls': self.has_tool_calls
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Response':
        """Create a Response from a dictionary"""
        tool_calls = [
            ToolCall.from_dict(tc) if isinstance(tc, dict) else tc
            for tc in data.get('tool_calls', [])
        ]
        return cls(
            text=data.get('text', ''),
            tool_calls=tool_calls,
            raw_response=data.get('raw_response', '')
        )

    def __repr__(self) -> str:
        tool_info = f", {len(self.tool_calls)} tool calls" if self.has_tool_calls else ""
        text_preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"Response(text='{text_preview}'{tool_info})"

    def __str__(self) -> str:
        """String representation for printing"""
        if self.is_tool_only:
            return f"[Tool Calls: {', '.join(self.get_tool_names())}]"
        elif self.is_text_only:
            return self.text
        else:
            return f"{self.text}\n[Tool Calls: {', '.join(self.get_tool_names())}]"