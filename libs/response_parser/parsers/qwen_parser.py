"""
Qwen format response parser

Handles responses with <tool_call> XML-like tags with automatic fixing of common issues.
If tool call tags are present but can't be parsed, raises an exception for handling.
"""

import re
import json
from typing import List, Optional, Dict, Any, Tuple
from ..base.parser import ResponseParser
from libs.common_types import Response, ToolCall


class MalformedToolCallError(Exception):
    """Raised when tool calls are detected but cannot be parsed."""

    def __init__(self, message: str, original_response: str, attempted_fixes: List[str]):
        super().__init__(message)
        self.original_response = original_response
        self.attempted_fixes = attempted_fixes


class QwenParser(ResponseParser):
    """
    Parser for Qwen format responses with improved error handling.

    Qwen uses XML format:
    <tool_call>
        <function=name>
        <parameter=key>value</parameter>
        </function>
    </tool_call>

    Or JSON fallback:
    <tool_call>
        {"function": "name", "parameters": {"key": "value"}}
    </tool_call>
    """

    def __init__(self):
        """Initialize parser."""
        super().__init__()
        self.format_type = 'qwen'

    def get_format_type(self) -> str:
        """Get the format type this parser handles."""
        return 'qwen'

    def is_tool_response(self, response: str) -> bool:
        """
        Check if response contains tool calls.

        Args:
            response: Response text to check

        Returns:
            True if response contains any tool call indicators
        """
        if not response:
            return False

        # Check for any tool call indicators
        indicators = [
            '<tool_call>',
            '</tool_call>',
            '<function=',
            '</function>',
            '"function":',  # JSON format
            "'function':"   # Single-quoted JSON
        ]

        return any(indicator in response for indicator in indicators)

    def parse(self, response_text: str) -> Response:
        """
        Parse response, attempting to fix common issues.

        Args:
            response_text: The response text to parse

        Returns:
            Response object with text and tool calls

        Raises:
            MalformedToolCallError: If tool calls are detected but cannot be parsed
        """
        if not response_text:
            return Response(text="", tool_calls=[], raw_response="")

        # Check if this looks like it has tool calls
        has_tool_indicators = self.is_tool_response(response_text)

        if not has_tool_indicators:
            # No tool calls, return as plain text
            return Response(text=response_text.strip(), tool_calls=[], raw_response=response_text)

        # Try to fix and parse tool calls
        tool_calls, fixed_response = self._attempt_tool_extraction(response_text)

        if tool_calls is None:
            # Tool calls were indicated but couldn't be parsed
            raise MalformedToolCallError(
                "Tool call indicators found but could not parse tool calls",
                original_response=response_text,
                attempted_fixes=self._get_attempted_fixes()
            )

        # Remove tool calls from text to get clean narrative
        text = self._remove_tool_calls_from_text(fixed_response)

        return Response(
            text=text,
            tool_calls=tool_calls,
            raw_response=response_text
        )

    def _attempt_tool_extraction(self, response_text: str) -> Tuple[Optional[List[ToolCall]], str]:
        """
        Attempt to extract tool calls with various fixes.

        Returns:
            (tool_calls, fixed_response) or (None, original) if failed
        """
        self.attempted_fixes = []

        # Try original first
        tool_calls = self._try_extract(response_text)
        if tool_calls is not None and len(tool_calls) > 0:
            return tool_calls, response_text

        # Fix 1: Add missing opening tag
        if '</tool_call>' in response_text and '<tool_call>' not in response_text:
            self.attempted_fixes.append("Added missing <tool_call> opening tag")
            fixed = '<tool_call>\n' + response_text
            tool_calls = self._try_extract(fixed)
            if tool_calls and len(tool_calls) > 0:
                return tool_calls, fixed

        # Fix 2: Add missing closing tag
        if '<tool_call>' in response_text and '</tool_call>' not in response_text:
            self.attempted_fixes.append("Added missing </tool_call> closing tag")
            fixed = response_text + '\n</tool_call>'
            tool_calls = self._try_extract(fixed)
            if tool_calls and len(tool_calls) > 0:
                return tool_calls, fixed

        # Fix 3: Convert single quotes to double quotes in JSON
        if "'" in response_text and '{' in response_text:
            self.attempted_fixes.append("Converted single quotes to double quotes")
            # Replace single quotes with double quotes in JSON-like content
            fixed = self._fix_single_quotes(response_text)
            tool_calls = self._try_extract(fixed)
            if tool_calls and len(tool_calls) > 0:
                return tool_calls, fixed

        # Fix 4: Handle XML format without wrapper tags
        if '<function=' in response_text and '<tool_call>' not in response_text:
            self.attempted_fixes.append("Wrapped bare XML function in tool_call tags")
            # Find the function block and wrap it
            func_match = re.search(r'(<function=.*?</function>)', response_text, re.DOTALL)
            if func_match:
                func_content = func_match.group(1)
                fixed = response_text.replace(func_content, f'<tool_call>\n{func_content}\n</tool_call>')
                tool_calls = self._try_extract(fixed)
                if tool_calls and len(tool_calls) > 0:
                    return tool_calls, fixed

        # Fix 5: Handle unclosed function tags
        if '<function=' in response_text and '</function>' not in response_text:
            self.attempted_fixes.append("Added missing </function> closing tag")
            # Find the function opening and add closing tag
            func_pattern = r'(<function=\w+>.*?)(?=<tool_call>|$)'
            func_match = re.search(func_pattern, response_text, re.DOTALL)
            if func_match:
                fixed = response_text[:func_match.end()] + '</function>' + response_text[func_match.end():]
                # Also check if we need to close tool_call
                if '<tool_call>' in fixed and '</tool_call>' not in fixed:
                    fixed = fixed + '\n</tool_call>'
                tool_calls = self._try_extract(fixed)
                if tool_calls and len(tool_calls) > 0:
                    return tool_calls, fixed

        # Fix 6: Handle unclosed tool_call with unclosed function
        if '<tool_call>' in response_text and '</tool_call>' not in response_text:
            self.attempted_fixes.append("Fixed unclosed tags (function and tool_call)")
            fixed = response_text

            # First close any unclosed function tags
            if '<function=' in fixed and '</function>' not in fixed:
                # Find last function opening
                func_matches = list(re.finditer(r'<function=\w+>', fixed))
                if func_matches:
                    last_func = func_matches[-1]
                    # Add closing function tag before where tool_call should close
                    fixed = fixed + '</function>'

            # Then close the tool_call
            fixed = fixed + '\n</tool_call>'
            tool_calls = self._try_extract(fixed)
            if tool_calls and len(tool_calls) > 0:
                return tool_calls, fixed

        # Fix 7: Handle incomplete JSON (common in streaming)
        if '<tool_call>' in response_text and '{' in response_text:
            self.attempted_fixes.append("Attempted to complete incomplete JSON")
            fixed = self._try_complete_json(response_text)
            if fixed != response_text:
                tool_calls = self._try_extract(fixed)
                if tool_calls and len(tool_calls) > 0:
                    return tool_calls, fixed

        return None, response_text

    def _try_extract(self, response_text: str) -> Optional[List[ToolCall]]:
        """
        Try to extract tool calls without raising exceptions.

        Returns:
            List of tool calls or None if extraction failed
        """
        try:
            return self.extract_tool_calls(response_text)
        except Exception:
            return None

    def extract_tool_calls(self, response_text: str) -> List[ToolCall]:
        """
        Extract tool calls from response text.

        Args:
            response_text: The response text

        Returns:
            List of ToolCall objects
        """
        if not response_text or '<tool_call>' not in response_text:
            return []

        tool_calls = []

        # Find all complete tool_call blocks
        pattern = r'<tool_call>(.*?)</tool_call>'
        matches = re.findall(pattern, response_text, re.DOTALL)

        for content in matches:
            content = content.strip()
            if not content:
                continue

            # Try to parse the content
            tool_call = self._parse_tool_content(content)
            if tool_call:
                tool_calls.append(tool_call)

        return tool_calls

    def _parse_tool_content(self, content: str) -> Optional[ToolCall]:
        """
        Parse tool call content into a ToolCall object.

        Args:
            content: The content between tool_call tags

        Returns:
            ToolCall object or None if parsing fails
        """
        # Try XML format first
        function_match = re.search(r'<function=(\w+)>', content)
        if function_match:
            function_name = function_match.group(1)

            # Extract parameters
            parameters = {}
            param_pattern = r'<parameter=(\w+)>(.*?)</parameter>'
            param_matches = re.findall(param_pattern, content, re.DOTALL)

            for param_name, param_value in param_matches:
                param_value = param_value.strip()
                # Try to parse as JSON if it looks like JSON
                if param_value.startswith('{') or param_value.startswith('['):
                    try:
                        param_value = json.loads(param_value)
                    except:
                        pass
                # Try to convert numbers
                elif param_value.replace('.', '').replace('-', '').isdigit():
                    try:
                        if '.' in param_value:
                            param_value = float(param_value)
                        else:
                            param_value = int(param_value)
                    except:
                        pass
                # Convert boolean strings
                elif param_value.lower() in ('true', 'false'):
                    param_value = param_value.lower() == 'true'

                parameters[param_name] = param_value

            return ToolCall(
                function=function_name,
                parameters=parameters,
                raw=f"<tool_call>{content}</tool_call>"
            )

        # Try JSON format
        try:
            # First try direct JSON parsing
            tool_data = json.loads(content)
            if isinstance(tool_data, dict) and 'function' in tool_data:
                return ToolCall(
                    function=tool_data['function'],
                    parameters=tool_data.get('parameters', {}),
                    raw=f"<tool_call>{content}</tool_call>"
                )
        except json.JSONDecodeError:
            # Try fixing common JSON issues
            fixed_content = self._fix_json_content(content)
            if fixed_content != content:
                try:
                    tool_data = json.loads(fixed_content)
                    if isinstance(tool_data, dict) and 'function' in tool_data:
                        return ToolCall(
                            function=tool_data['function'],
                            parameters=tool_data.get('parameters', {}),
                            raw=f"<tool_call>{content}</tool_call>"
                        )
                except:
                    pass

        return None

    def _fix_single_quotes(self, text: str) -> str:
        """
        Convert single quotes to double quotes in JSON-like content.
        """
        # Look for tool_call blocks with single-quoted JSON
        if '<tool_call>' in text and "'" in text:
            # Extract content between tool_call tags (including the tags)
            pattern = r'(<tool_call>.*?</tool_call>)'
            matches = re.findall(pattern, text, re.DOTALL)

            for original_block in matches:
                # Extract just the content
                content_pattern = r'<tool_call>(.*?)</tool_call>'
                content_match = re.search(content_pattern, original_block, re.DOTALL)
                if not content_match:
                    continue

                content = content_match.group(1).strip()

                # Check if it looks like single-quoted JSON
                if content.startswith('{') and "'" in content:
                    # Try a more careful replacement
                    # Look for patterns like 'key': or ': 'value'
                    fixed_content = content

                    # Replace 'key': patterns
                    fixed_content = re.sub(r"'([^']+)'(\s*):", r'"\1"\2:', fixed_content)
                    # Replace : 'value' patterns (including nested objects/arrays)
                    fixed_content = re.sub(r":\s*'([^']*)'", r': "\1"', fixed_content)

                    # Update the text with fixed content
                    # Keep the original whitespace by replacing the whole block
                    fixed_block = f'<tool_call>\n{fixed_content}\n</tool_call>'
                    text = text.replace(original_block, fixed_block)

        return text

    def _try_complete_json(self, text: str) -> str:
        """
        Try to complete incomplete JSON in tool calls.
        """
        # Find incomplete JSON in tool_call tags
        pattern = r'<tool_call>\s*(\{[^}]*?)(?:</tool_call>|$)'
        match = re.search(pattern, text, re.DOTALL)

        if match:
            json_part = match.group(1)
            # Check if it's incomplete
            if json_part.count('{') > json_part.count('}'):
                # Try to complete it
                # Count what's missing
                missing_braces = json_part.count('{') - json_part.count('}')
                completed = json_part + '}' * missing_braces

                # Try to parse to validate
                try:
                    json.loads(completed)
                    # If successful, update the text
                    return text.replace(json_part, completed)
                except:
                    pass

        return text

    def _fix_json_content(self, content: str) -> str:
        """
        Try to fix common JSON issues.
        """
        fixed = content

        # Remove trailing commas
        fixed = re.sub(r',\s*}', '}', fixed)
        fixed = re.sub(r',\s*]', ']', fixed)

        # Fix unquoted keys (simple cases)
        fixed = re.sub(r'(\{|,)\s*(\w+):', r'\1"\2":', fixed)

        return fixed

    def _remove_tool_calls_from_text(self, text: str) -> str:
        """
        Remove tool calls from text to get clean narrative.
        """
        # Remove complete tool_call blocks
        text = re.sub(r'<tool_call>.*?</tool_call>', '', text, flags=re.DOTALL)

        # Remove incomplete tool calls
        text = re.sub(r'<tool_call>.*$', '', text)

        # Remove bare function blocks
        text = re.sub(r'<function=.*?</function>', '', text, flags=re.DOTALL)

        # Clean up extra whitespace
        text = re.sub(r'\s+', ' ', text)

        return text.strip()

    def _get_attempted_fixes(self) -> List[str]:
        """Get list of fixes that were attempted."""
        return getattr(self, 'attempted_fixes', [])