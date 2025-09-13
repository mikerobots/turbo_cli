"""
Tool formatters for different LLM backends.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from xml.etree import ElementTree as ET
import json


class ToolFormatter(ABC):
    """Abstract base class for tool formatters."""
    
    @abstractmethod
    def format_tools(self, tools: List[Dict[str, Any]]) -> str:
        """
        Format tools for the specific LLM backend.
        
        Args:
            tools: List of tool dictionaries.
            
        Returns:
            Formatted string for the LLM.
        """
        pass
    
    @abstractmethod
    def parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """
        Parse a tool call from the LLM response.
        
        Args:
            response: The LLM response string.
            
        Returns:
            Parsed tool call as a dictionary or None if no tool call found.
        """
        pass


class QwenFormatter(ToolFormatter):
    """Formatter for Qwen-style XML tool format."""
    
    def format_tools(self, tools: List[Dict[str, Any]]) -> str:
        """Format tools in Qwen XML style."""
        lines = ["<tools>"]
        
        for tool in tools:
            lines.append("<function>")
            lines.append(f"<name>{tool['name']}</name>")
            lines.append(f"<description>{tool['description']}</description>")
            lines.append("<parameters>")
            
            params = tool.get('parameters', {})
            properties = params.get('properties', {})
            required = params.get('required', [])
            
            for param_name, param_info in properties.items():
                lines.append("<parameter>")
                lines.append(f"<name>{param_name}</name>")
                lines.append(f"<type>{param_info.get('type', 'string')}</type>")
                lines.append(f"<description>{param_info.get('description', '')}</description>")
                
                # Add optional fields
                if 'default' in param_info:
                    lines.append(f"<default>{param_info['default']}</default>")
                if 'enum' in param_info:
                    lines.append(f"<enum>{json.dumps(param_info['enum'])}</enum>")
                if 'minimum' in param_info:
                    lines.append(f"<minimum>{param_info['minimum']}</minimum>")
                if 'maximum' in param_info:
                    lines.append(f"<maximum>{param_info['maximum']}</maximum>")
                if 'items' in param_info:
                    lines.append(f"<items>{json.dumps(param_info['items'])}</items>")
                if 'properties' in param_info:
                    lines.append(f"<properties>{json.dumps(param_info['properties'])}</properties>")
                if 'minItems' in param_info:
                    lines.append(f"<minItems>{param_info['minItems']}</minItems>")
                if 'minLength' in param_info:
                    lines.append(f"<minLength>{param_info['minLength']}</minLength>")
                
                lines.append("</parameter>")
            
            if required:
                lines.append(f"<required>{json.dumps(required)}</required>")
            
            lines.append("</parameters>")
            lines.append("</function>")
        
        lines.append("</tools>")
        return "\n".join(lines)
    
    def parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse Qwen-style XML tool call."""
        import re
        
        # Look for tool_call block
        tool_call_pattern = r'<tool_call>(.*?)</tool_call>'
        match = re.search(tool_call_pattern, response, re.DOTALL)
        
        if not match:
            return None
        
        tool_call_content = match.group(1)
        
        # Extract function name
        func_pattern = r'<function=([^>]+)>'
        func_match = re.search(func_pattern, tool_call_content)
        
        if not func_match:
            return None
        
        function_name = func_match.group(1)
        
        # Extract parameters
        param_pattern = r'<parameter=([^>]+)>(.*?)</parameter>'
        params = {}
        
        for param_match in re.finditer(param_pattern, tool_call_content, re.DOTALL):
            param_name = param_match.group(1)
            param_value = param_match.group(2).strip()
            
            # Try to parse as JSON if it looks like JSON
            if param_value.startswith(('[', '{')) or param_value in ['true', 'false', 'null']:
                try:
                    params[param_name] = json.loads(param_value)
                except:
                    params[param_name] = param_value
            else:
                # Try to parse as number if it looks like a number
                try:
                    if '.' in param_value:
                        params[param_name] = float(param_value)
                    else:
                        params[param_name] = int(param_value)
                except ValueError:
                    params[param_name] = param_value
        
        return {
            "function": function_name,
            "parameters": params
        }


class OpenAIFormatter(ToolFormatter):
    """Formatter for OpenAI-style JSON tool format."""
    
    def format_tools(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format tools in OpenAI JSON style."""
        formatted_tools = []
        
        for tool in tools:
            formatted_tool = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool.get("parameters", {})
                }
            }
            formatted_tools.append(formatted_tool)
        
        return formatted_tools
    
    def parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse OpenAI-style JSON tool call."""
        # OpenAI typically returns tool calls in a structured format
        # This is a simplified parser - actual implementation would depend on API response
        try:
            data = json.loads(response)
            if "function_call" in data:
                return {
                    "function": data["function_call"]["name"],
                    "parameters": json.loads(data["function_call"]["arguments"])
                }
        except:
            pass
        
        return None


class AnthropicFormatter(ToolFormatter):
    """Formatter for Anthropic Claude-style tool format."""
    
    def format_tools(self, tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format tools in Anthropic/Claude style."""
        formatted_tools = []
        
        for tool in tools:
            formatted_tool = {
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool.get("parameters", {})
            }
            formatted_tools.append(formatted_tool)
        
        return formatted_tools
    
    def parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse Anthropic-style tool call."""
        # Anthropic uses a specific format for tool calls
        # This is a simplified parser
        import re
        
        # Look for tool use blocks
        tool_use_pattern = r'<tool_use>(.*?)</tool_use>'
        match = re.search(tool_use_pattern, response, re.DOTALL)
        
        if match:
            try:
                tool_data = json.loads(match.group(1))
                return {
                    "function": tool_data.get("tool_name"),
                    "parameters": tool_data.get("parameters", {})
                }
            except:
                pass
        
        return None


class LlamaFormatter(ToolFormatter):
    """Formatter for Llama-style function calling."""
    
    def format_tools(self, tools: List[Dict[str, Any]]) -> str:
        """Format tools for Llama models."""
        # Llama typically uses a text-based format
        lines = ["Available functions:"]
        
        for tool in tools:
            lines.append(f"\n{tool['name']}: {tool['description']}")
            
            params = tool.get('parameters', {})
            properties = params.get('properties', {})
            required = params.get('required', [])
            
            if properties:
                lines.append("  Parameters:")
                for param_name, param_info in properties.items():
                    req_marker = " (required)" if param_name in required else " (optional)"
                    lines.append(f"    - {param_name}: {param_info.get('type', 'string')} - {param_info.get('description', '')}{req_marker}")
        
        lines.append("\nTo use a function, respond with: FUNCTION: function_name PARAMS: {json_parameters}")
        
        return "\n".join(lines)
    
    def parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse Llama-style function call."""
        import re
        
        pattern = r'FUNCTION:\s*(\w+)\s*PARAMS:\s*({.*})'
        match = re.search(pattern, response)
        
        if match:
            try:
                return {
                    "function": match.group(1),
                    "parameters": json.loads(match.group(2))
                }
            except:
                pass
        
        return None


class FormatterFactory:
    """Factory for creating tool formatters."""
    
    _formatters = {
        'qwen': QwenFormatter,
        'openai': OpenAIFormatter,
        'anthropic': AnthropicFormatter,
        'claude': AnthropicFormatter,  # Alias
        'llama': LlamaFormatter,
    }
    
    @classmethod
    def get_formatter(cls, format_type: str) -> ToolFormatter:
        """
        Get a formatter for the specified format type.
        
        Args:
            format_type: The type of formatter ('qwen', 'openai', 'anthropic', 'llama').
            
        Returns:
            An instance of the appropriate formatter.
            
        Raises:
            ValueError: If the format type is not supported.
        """
        formatter_class = cls._formatters.get(format_type.lower())
        if not formatter_class:
            raise ValueError(f"Unsupported format type: {format_type}. Supported: {list(cls._formatters.keys())}")
        
        return formatter_class()
    
    @classmethod
    def list_formats(cls) -> List[str]:
        """Get a list of supported format types."""
        return list(cls._formatters.keys())