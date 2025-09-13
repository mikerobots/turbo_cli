"""
Qwen format response parser

Handles responses with <tool_call> XML-like tags
"""

import re
import json
from typing import Dict, Any, List, Optional
from .base import ResponseParser
from common_types import Response, ToolCall


class QwenParser(ResponseParser):
    """
    Parser for Qwen format responses

    Qwen uses XML-like tags: <tool_call>{"function": "name", "parameters": {...}}</tool_call>
    """

    def get_format_type(self) -> str:
        """Get the format type"""
        return 'qwen'

    def is_tool_response(self, response: str) -> bool:
        """
        Check if response contains tool call markers

        Works with partial responses - only checks for opening tag
        """
        if not response:
            return False
        return '<tool_call>' in response

    def parse(self, response_text: str) -> Response:
        """
        Parse Qwen format response into text and tool calls

        Args:
            response_text: Complete or partial response

        Returns:
            Response object with separated text and tool calls
        """
        if not response_text:
            return Response(text="", tool_calls=[], raw_response="")

        # Extract tool calls
        tool_calls = self.extract_tool_calls(response_text)

        # Remove tool calls from text to get clean narrative
        text = response_text
        if tool_calls:
            # Remove all tool_call tags and their content
            text = re.sub(r'<tool_call>.*?</tool_call>', '', text, flags=re.DOTALL)
            # Also remove incomplete tool calls at the end (for streaming)
            text = re.sub(r'<tool_call>.*$', '', text)
            # Clean up extra whitespace
            text = re.sub(r'\s+', ' ', text).strip()

        return Response(
            text=text,
            tool_calls=tool_calls,
            raw_response=response_text
        )

    def extract_tool_calls(self, response_text: str) -> List[ToolCall]:
        """
        Extract tool calls from Qwen format response

        Args:
            response_text: The response text

        Returns:
            List of ToolCall objects
        """
        if not response_text or '<tool_call>' not in response_text:
            return []

        tool_calls = []

        # Use XML parsing for better reliability
        # First, extract complete tool_call blocks using a simple approach
        # Since we're dealing with potentially incomplete XML, we'll be careful

        # Find all complete tool_call blocks
        current_pos = 0
        while True:
            # Find the next opening tag
            start_idx = response_text.find('<tool_call>', current_pos)
            if start_idx == -1:
                break

            # Find the corresponding closing tag
            end_idx = response_text.find('</tool_call>', start_idx)
            if end_idx == -1:
                # No closing tag found - might be partial response
                break

            # Extract the content between tags
            content_start = start_idx + len('<tool_call>')
            content = response_text[content_start:end_idx].strip()

            # Get the raw tool call string (including tags)
            raw_tool_call = response_text[start_idx:end_idx + len('</tool_call>')]

            # Move position forward
            current_pos = end_idx + len('</tool_call>')

            # Try to parse the content
            if content:
                tool_call = self._parse_tool_content(content, raw_tool_call)
                if tool_call:
                    tool_calls.append(tool_call)

        return tool_calls

    def _parse_tool_content(self, content: str, raw: str) -> Optional[ToolCall]:
        """
        Parse tool call content into a ToolCall object

        Args:
            content: The JSON content between tool_call tags
            raw: The raw tool call string including tags

        Returns:
            ToolCall object or None if parsing fails
        """
        try:
            # Parse the JSON content
            tool_data = json.loads(content)

            # Ensure it has the expected structure
            if self.validate_tool_call(tool_data):
                return ToolCall(
                    function=tool_data['function'],
                    parameters=tool_data.get('parameters', {}),
                    raw=raw
                )
            else:
                # Try to fix common issues
                fixed = self._fix_tool_call(tool_data)
                if fixed:
                    return ToolCall(
                        function=fixed['function'],
                        parameters=fixed.get('parameters', {}),
                        raw=raw
                    )

        except json.JSONDecodeError:
            # Try to handle malformed JSON
            fixed = self._try_parse_malformed(content)
            if fixed:
                return ToolCall(
                    function=fixed['function'],
                    parameters=fixed.get('parameters', {}),
                    raw=raw
                )
        except Exception:
            # Skip malformed tool calls
            pass

        return None

    def _fix_tool_call(self, tool_data: Any) -> Optional[Dict[str, Any]]:
        """
        Try to fix common tool call format issues

        Args:
            tool_data: Parsed but potentially malformed tool data

        Returns:
            Fixed tool call or None if unfixable
        """
        if not isinstance(tool_data, dict):
            return None

        # Common fixes
        fixed = {}

        # Handle different function name keys
        function_name = (
            tool_data.get('function') or
            tool_data.get('name') or
            tool_data.get('tool_name')
        )
        if not function_name:
            return None

        fixed['function'] = function_name

        # Handle different parameter keys
        parameters = (
            tool_data.get('parameters') or
            tool_data.get('params') or
            tool_data.get('arguments') or
            {}
        )

        # Ensure parameters is a dict
        if not isinstance(parameters, dict):
            parameters = {}

        fixed['parameters'] = parameters

        return fixed if self.validate_tool_call(fixed) else None

    def _try_parse_malformed(self, content: str) -> Optional[Dict[str, Any]]:
        """
        Try to parse malformed JSON tool calls

        Args:
            content: Malformed JSON string

        Returns:
            Parsed tool call or None
        """
        # Try fixing common JSON issues
        content = content.strip()

        # Fix single quotes to double quotes
        if "'" in content:
            try:
                # Simple replacement (not perfect but handles many cases)
                fixed = content.replace("'", '"')
                tool_data = json.loads(fixed)
                return self._fix_tool_call(tool_data)
            except:
                pass

        # Try to extract function name and parameters manually
        # Pattern: function: name, parameters: {...}
        func_pattern = r'["\']?function["\']?\s*:\s*["\']?(\w+)["\']?'
        param_pattern = r'["\']?parameters["\']?\s*:\s*(\{[^}]*\})'

        func_match = re.search(func_pattern, content, re.IGNORECASE)
        param_match = re.search(param_pattern, content, re.IGNORECASE)

        if func_match:
            function_name = func_match.group(1)
            parameters = {}

            if param_match:
                try:
                    parameters = json.loads(param_match.group(1))
                except:
                    # Try to parse as simple key-value pairs
                    param_str = param_match.group(1)
                    # Simple extraction of key: value pairs
                    kv_pattern = r'["\']?(\w+)["\']?\s*:\s*["\']?([^,"}]+)["\']?'
                    for key, value in re.findall(kv_pattern, param_str):
                        # Try to convert to appropriate type
                        try:
                            parameters[key] = json.loads(value)
                        except:
                            parameters[key] = value

            return {
                'function': function_name,
                'parameters': parameters
            }

        return None