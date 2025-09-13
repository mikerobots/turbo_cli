"""
Tools Manager for dynamic loading and format translation of tool definitions.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from base import get_logger


class ToolsManager:
    """Manages tool definitions and translates them to various formats."""
    
    def __init__(self, definitions_dir: Optional[str] = None):
        """
        Initialize the ToolsManager.
        
        Args:
            definitions_dir: Path to the directory containing tool JSON files.
                           Defaults to 'tools/definitions' relative to the module.
        """
        self.logger = get_logger()
        
        if definitions_dir is None:
            # Default to tools/definitions directory
            module_dir = Path(__file__).parent
            self.definitions_dir = module_dir / "definitions"
        else:
            self.definitions_dir = Path(definitions_dir)
        
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.load_tools()
    
    def load_tools(self) -> None:
        """Load all tool definitions from JSON files in the definitions directory."""
        if not self.definitions_dir.exists():
            self.logger.log_error(
                f"Tool definitions directory not found: {self.definitions_dir}",
                context="tools_loading"
            )
            return
        
        json_files = list(self.definitions_dir.glob("*.json"))
        self.logger.log_system_event(
            f"Loading {len(json_files)} tool definitions from {self.definitions_dir}"
        )
        
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    tool_data = json.load(f)
                    tool_name = tool_data.get('name')
                    
                    if not tool_name:
                        self.logger.log_error(
                            f"Tool definition missing 'name' field: {json_file}",
                            context="tools_loading"
                        )
                        continue
                    
                    self.tools[tool_name] = tool_data
                    self.logger.log_system_event(f"Loaded tool: {tool_name}")
                    
            except json.JSONDecodeError as e:
                self.logger.log_error(
                    f"Invalid JSON in {json_file}: {e}",
                    context="tools_loading"
                )
            except Exception as e:
                self.logger.log_error(
                    f"Error loading {json_file}: {e}",
                    context="tools_loading"
                )
        
        self.logger.log_system_event(
            f"Successfully loaded {len(self.tools)} tools"
        )
    
    def get_tool(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific tool definition by name.
        
        Args:
            name: The name of the tool.
            
        Returns:
            The tool definition dictionary or None if not found.
        """
        return self.tools.get(name)
    
    def list_tools(self) -> List[str]:
        """
        Get a list of all available tool names.
        
        Returns:
            List of tool names.
        """
        return list(self.tools.keys())
    
    def get_all_tools(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all tool definitions.
        
        Returns:
            Dictionary of all tools keyed by name.
        """
        return self.tools.copy()
    
    def to_qwen_format(self, tool_names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Convert tool definitions to Qwen-compatible format.
        
        Qwen format expects:
        {
            "type": "function",
            "function": {
                "name": "tool_name",
                "description": "tool description",
                "parameters": {
                    "type": "object",
                    "properties": {...},
                    "required": [...]
                }
            }
        }
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools.
        
        Returns:
            List of tools in Qwen format.
        """
        if tool_names is None:
            tools_to_convert = self.tools.values()
        else:
            tools_to_convert = [
                self.tools[name] for name in tool_names 
                if name in self.tools
            ]
        
        qwen_tools = []
        for tool in tools_to_convert:
            qwen_tool = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["parameters"]
                }
            }
            qwen_tools.append(qwen_tool)
        
        return qwen_tools
    
    def to_openai_format(self, tool_names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Convert tool definitions to OpenAI-compatible format.
        
        OpenAI format is similar to Qwen:
        {
            "type": "function",
            "function": {
                "name": "tool_name",
                "description": "tool description",
                "parameters": {
                    "type": "object",
                    "properties": {...},
                    "required": [...]
                }
            }
        }
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools.
        
        Returns:
            List of tools in OpenAI format.
        """
        # OpenAI format is the same as Qwen format
        return self.to_qwen_format(tool_names)
    
    def to_anthropic_format(self, tool_names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Convert tool definitions to Anthropic Claude format.
        
        Anthropic format:
        {
            "name": "tool_name",
            "description": "tool description",
            "input_schema": {
                "type": "object",
                "properties": {...},
                "required": [...]
            }
        }
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools.
        
        Returns:
            List of tools in Anthropic format.
        """
        if tool_names is None:
            tools_to_convert = self.tools.values()
        else:
            tools_to_convert = [
                self.tools[name] for name in tool_names 
                if name in self.tools
            ]
        
        anthropic_tools = []
        for tool in tools_to_convert:
            anthropic_tool = {
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool["parameters"]
            }
            anthropic_tools.append(anthropic_tool)
        
        return anthropic_tools
    
    def validate_tool_call(self, tool_name: str, parameters: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate that a tool call has the required parameters.
        
        Args:
            tool_name: Name of the tool to validate.
            parameters: Parameters provided for the tool call.
        
        Returns:
            Tuple of (is_valid, error_message).
        """
        if tool_name not in self.tools:
            return False, f"Tool '{tool_name}' not found"
        
        tool = self.tools[tool_name]
        required_params = tool["parameters"].get("required", [])
        
        missing_params = []
        for param in required_params:
            if param not in parameters:
                missing_params.append(param)
        
        if missing_params:
            return False, f"Missing required parameters: {', '.join(missing_params)}"
        
        return True, None
    
    def get_tool_example(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get the example usage for a specific tool.
        
        Args:
            tool_name: Name of the tool.
        
        Returns:
            Example usage dictionary or None if not found.
        """
        tool = self.tools.get(tool_name)
        if tool:
            return tool.get("example_usage")
        return None
    
    def add_tool(self, tool_definition: Dict[str, Any], save: bool = True) -> bool:
        """
        Add a new tool definition.
        
        Args:
            tool_definition: The tool definition dictionary.
            save: Whether to save the tool to a JSON file.
        
        Returns:
            True if successful, False otherwise.
        """
        try:
            tool_name = tool_definition.get("name")
            if not tool_name:
                self.logger.log_error("Tool definition missing 'name' field", context="tools_add")
                return False
            
            self.tools[tool_name] = tool_definition
            
            if save:
                file_path = self.definitions_dir / f"{tool_name}.json"
                with open(file_path, 'w') as f:
                    json.dump(tool_definition, f, indent=4)
                self.logger.log_system_event(f"Saved tool '{tool_name}' to {file_path}")
            
            return True
            
        except Exception as e:
            self.logger.log_error(f"Error adding tool: {e}", context="tools_add")
            return False
    
    def remove_tool(self, tool_name: str, delete_file: bool = True) -> bool:
        """
        Remove a tool definition.
        
        Args:
            tool_name: Name of the tool to remove.
            delete_file: Whether to delete the JSON file.
        
        Returns:
            True if successful, False otherwise.
        """
        if tool_name not in self.tools:
            return False
        
        del self.tools[tool_name]
        
        if delete_file:
            file_path = self.definitions_dir / f"{tool_name}.json"
            if file_path.exists():
                file_path.unlink()
                self.logger.log_system_event(f"Deleted tool file: {file_path}")
        
        return True
    
    def reload_tools(self) -> None:
        """Reload all tool definitions from disk."""
        self.tools.clear()
        self.load_tools()
    
    def export_to_format(self, format_name: str, output_file: str, 
                        tool_names: Optional[List[str]] = None) -> bool:
        """
        Export tools to a specific format and save to file.
        
        Args:
            format_name: Format to export to ('qwen', 'openai', 'anthropic').
            output_file: Path to save the exported tools.
            tool_names: Specific tools to export, or None for all.
        
        Returns:
            True if successful, False otherwise.
        """
        try:
            format_converters = {
                'qwen': self.to_qwen_format,
                'openai': self.to_openai_format,
                'anthropic': self.to_anthropic_format
            }
            
            if format_name not in format_converters:
                self.logger.log_error(
                    f"Unknown format: {format_name}. Supported: {list(format_converters.keys())}",
                    context="tools_export"
                )
                return False
            
            converter = format_converters[format_name]
            formatted_tools = converter(tool_names)
            
            with open(output_file, 'w') as f:
                json.dump(formatted_tools, f, indent=2)
            
            self.logger.log_system_event(
                f"Exported {len(formatted_tools)} tools to {output_file} in {format_name} format"
            )
            return True
            
        except Exception as e:
            self.logger.log_error(f"Error exporting tools: {e}", context="tools_export")
            return False