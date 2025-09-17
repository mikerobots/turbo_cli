"""
Tools Manager for dynamic loading and format translation of tool definitions.
"""

import json
import os
import importlib.util
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional, Type
from base import get_logger
from .base_tool import Tool
from .formatters import FormatterFactory, ToolFormatter
from .tool_validator import ToolValidator, ValidatorChain, ShellCommandValidator, FileOperationValidator


class ToolsManager:
    """Manages tool definitions and translates them to various formats."""
    
    def __init__(self, root_dir: str, definitions_dir: Optional[str] = None, format_type: str = 'qwen'):
        """
        Initialize the ToolsManager.

        Args:
            root_dir: Root directory for path validation in validators (required).
                     This should be the CLI working directory to ensure all file operations
                     are restricted to the appropriate scope.
            definitions_dir: Path to the directory containing tool Python files.
                           Defaults to 'tools/definitions' relative to the module.
            format_type: Default format type for tool formatting ('qwen', 'openai', 'anthropic', 'llama').
        """
        self.logger = get_logger()

        if definitions_dir is None:
            # Default to tools/definitions directory
            module_dir = Path(__file__).parent.parent  # Go up one level since we're now in base/
            self.definitions_dir = module_dir / "definitions"
        else:
            self.definitions_dir = Path(definitions_dir)

        self.tools: Dict[str, Tool] = {}
        self.format_type = format_type
        self.formatter = FormatterFactory.get_formatter(format_type)
        self.root_dir = Path(root_dir)

        # Tool validators - maps tool name to validator or validator chain
        self.tool_validators: Dict[str, ToolValidator] = {}

        self.load_tools()
        self._setup_default_validators()
    
    def load_tools(self) -> None:
        """Load all tool definitions from Python files in the definitions directory."""
        if not self.definitions_dir.exists():
            self.logger.log_error(
                f"Tool definitions directory not found: {self.definitions_dir}",
                context="tools_loading"
            )
            return
        
        # Load Python tool modules
        python_files = list(self.definitions_dir.glob("*.py"))
        self.logger.log_system_event(
            f"Loading tool definitions from {self.definitions_dir}"
        )
        
        for py_file in python_files:
            if py_file.name.startswith('__'):
                continue  # Skip __init__.py and similar files
                
            try:
                # Load the module with proper package context
                module_name = py_file.stem
                # Use full package name for proper relative imports
                full_module_name = f"libs.tools.definitions.{module_name}"
                spec = importlib.util.spec_from_file_location(full_module_name, py_file)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    # Set the package attribute to enable relative imports
                    module.__package__ = "libs.tools.definitions"
                    spec.loader.exec_module(module)
                    
                    # Look for a 'tool' attribute or Tool subclass
                    if hasattr(module, 'tool') and isinstance(module.tool, Tool):
                        tool_instance = module.tool
                        self.tools[tool_instance.name] = tool_instance
                        self.logger.log_system_event(f"Loaded tool: {tool_instance.name}")
                    else:
                        # Look for Tool subclasses
                        for attr_name in dir(module):
                            attr = getattr(module, attr_name)
                            if (isinstance(attr, type) and 
                                issubclass(attr, Tool) and 
                                attr != Tool):
                                tool_instance = attr()
                                self.tools[tool_instance.name] = tool_instance
                                self.logger.log_system_event(f"Loaded tool: {tool_instance.name}")
                                break
                    
            except Exception as e:
                self.logger.log_error(
                    f"Error loading {py_file}: {e}",
                    context="tools_loading"
                )
        
        # Also check for legacy JSON files and convert them
        json_files = list(self.definitions_dir.glob("*.json"))
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    tool_data = json.load(f)
                    self.logger.log_system_event(
                        f"Found legacy JSON tool: {tool_data.get('name', 'unknown')}. "
                        "Consider converting to Python format."
                    )
            except Exception as e:
                pass
        
        self.logger.log_system_event(
            f"Successfully loaded {len(self.tools)} tools"
        )
    
    def get_tool(self, name: str) -> Optional[Tool]:
        """
        Get a specific tool instance by name.
        
        Args:
            name: The name of the tool.
            
        Returns:
            The tool instance or None if not found.
        """
        return self.tools.get(name)
    
    def list_tools(self, tags: Optional[List[str]] = None) -> List[str]:
        """
        Get a list of available tool names, optionally filtered by tags.
        
        Args:
            tags: Optional list of tags to filter by. If provided, only tools
                  that have at least one of these tags will be returned.
        
        Returns:
            List of tool names.
        """
        if tags is None:
            return list(self.tools.keys())
        
        filtered_tools = []
        for name, tool in self.tools.items():
            # Check if tool has any of the requested tags
            if any(tag in tool.tags for tag in tags):
                filtered_tools.append(name)
        
        return filtered_tools
    
    def get_all_tools(self, tags: Optional[List[str]] = None) -> Dict[str, Tool]:
        """
        Get tool instances, optionally filtered by tags.
        
        Args:
            tags: Optional list of tags to filter by. If provided, only tools
                  that have at least one of these tags will be returned.
        
        Returns:
            Dictionary of tool instances keyed by name.
        """
        if tags is None:
            return self.tools.copy()
        
        filtered_tools = {}
        for name, tool in self.tools.items():
            # Check if tool has any of the requested tags
            if any(tag in tool.tags for tag in tags):
                filtered_tools[name] = tool
        
        return filtered_tools
    
    def get_tools_as_dicts(self, tags: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Get tools as dictionary representations, optionally filtered by tags.
        
        Args:
            tags: Optional list of tags to filter by.
        
        Returns:
            List of tool dictionaries.
        """
        tools = self.get_all_tools(tags)
        return [tool.to_dict() for tool in tools.values()]
    
    def _setup_default_validators(self):
        """Set up default validators for potentially dangerous tools."""
        # Add validator for shell command tool
        if 'run_shell_command' in self.tools:
            self.add_validator('run_shell_command', ShellCommandValidator(self.root_dir))

        # Add validator for file operations
        file_tools = ['write_file', 'replace', 'delete_file', 'list_directory', 'read_file', 'glob']
        for tool_name in file_tools:
            if tool_name in self.tools:
                self.add_validator(tool_name, FileOperationValidator(self.root_dir))

        self.logger.log_system_event(f"Set up validators for {len(self.tool_validators)} tools")

    def add_validator(self, tool_name: str, validator: ToolValidator) -> bool:
        """
        Add a validator for a specific tool.

        Args:
            tool_name: Name of the tool to add validator for
            validator: The validator instance

        Returns:
            True if successful, False if tool doesn't exist
        """
        if tool_name not in self.tools:
            self.logger.log_error(f"Cannot add validator: tool '{tool_name}' not found")
            return False

        # If there's already a validator, create a chain
        if tool_name in self.tool_validators:
            existing = self.tool_validators[tool_name]
            if isinstance(existing, ValidatorChain):
                existing.add_validator(validator)
            else:
                # Create a chain with both validators
                self.tool_validators[tool_name] = ValidatorChain([existing, validator])
        else:
            self.tool_validators[tool_name] = validator

        self.logger.log_system_event(f"Added validator for tool '{tool_name}'")
        return True

    def remove_validator(self, tool_name: str, validator_class: Optional[type] = None) -> bool:
        """
        Remove validator(s) from a tool.

        Args:
            tool_name: Name of the tool
            validator_class: If specified, only remove validators of this class.
                           If None, remove all validators for the tool.

        Returns:
            True if validators were removed, False otherwise
        """
        if tool_name not in self.tool_validators:
            return False

        if validator_class is None:
            # Remove all validators
            del self.tool_validators[tool_name]
            self.logger.log_system_event(f"Removed all validators for tool '{tool_name}'")
            return True

        # Remove specific validator class
        validator = self.tool_validators[tool_name]
        if isinstance(validator, ValidatorChain):
            validator.remove_validator(validator_class)
            # If chain is empty, remove it
            if not validator.validators:
                del self.tool_validators[tool_name]
        elif isinstance(validator, validator_class):
            del self.tool_validators[tool_name]

        return True

    def validate_tool_parameters(self, tool_name: str, parameters: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate tool parameters using both structural validation and custom validators.

        Args:
            tool_name: Name of the tool
            parameters: Parameters to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        # First do structural validation
        tool = self.get_tool(tool_name)
        if not tool:
            return False, f"Tool '{tool_name}' not found"

        is_valid, error_msg = tool.validate_params(parameters)
        if not is_valid:
            return False, error_msg

        # Then run custom validators if present
        if tool_name in self.tool_validators:
            validator = self.tool_validators[tool_name]
            is_valid, error_msg = validator.validate(parameters)
            if not is_valid:
                return False, error_msg

        return True, None

    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Any:
        """
        Execute a tool with the given parameters.
        
        Args:
            tool_name: Name of the tool to execute.
            parameters: Parameters for the tool.
            
        Returns:
            The result of the tool execution.
            
        Raises:
            ValueError: If tool not found or validation fails.
        """
        tool = self.get_tool(tool_name)
        if not tool:
            raise ValueError(f"Tool '{tool_name}' not found")
        
        # Validate parameters (includes both structural and custom validation)
        is_valid, error_msg = self.validate_tool_parameters(tool_name, parameters)
        if not is_valid:
            raise ValueError(f"Validation failed: {error_msg}")
        
        # Execute the tool
        result = await tool.execute(**parameters)
        
        # Log the execution
        self.logger.log_system_event(
            f"Executed tool '{tool_name}' with parameters: {parameters}"
        )
        
        return result
    
    def get_tools_by_tag(self, tag: str) -> Dict[str, Tool]:
        """
        Get all tools that have a specific tag.
        
        Args:
            tag: The tag to filter by.
        
        Returns:
            Dictionary of tool instances that have the specified tag.
        """
        return self.get_all_tools(tags=[tag])
    
    def get_tools_by_tags(self, tags: List[str], match_all: bool = False) -> Dict[str, Tool]:
        """
        Get all tools that match the given tags.
        
        Args:
            tags: List of tags to filter by.
            match_all: If True, tools must have ALL tags. If False (default),
                      tools need only have at least one of the tags.
        
        Returns:
            Dictionary of matching tool instances.
        """
        if not match_all:
            return self.get_all_tools(tags)
        
        # For match_all, tools must have all requested tags
        filtered_tools = {}
        for name, tool in self.tools.items():
            if all(tag in tool.tags for tag in tags):
                filtered_tools[name] = tool
        
        return filtered_tools
    
    def get_all_tags(self) -> List[str]:
        """
        Get a list of all unique tags used by loaded tools.
        
        Returns:
            List of unique tags.
        """
        all_tags = set()
        for tool in self.tools.values():
            all_tags.update(tool.tags)
        return sorted(list(all_tags))
    
    def format_tools(self, tool_names: Optional[List[str]] = None, format_type: Optional[str] = None, tags: Optional[List[str]] = None) -> Any:
        """
        Format tools for a specific LLM backend.
        
        Args:
            tool_names: List of specific tool names to format. If None, formats all tools
                       (or filtered by tags if tags are provided).
            format_type: Format type to use. If None, uses the default format type.
            tags: Optional list of tags to filter tools by.
            
        Returns:
            Formatted tools (string or list depending on formatter).
        """
        formatter = self.formatter
        if format_type and format_type != self.format_type:
            formatter = FormatterFactory.get_formatter(format_type)
        
        if tool_names is None:
            # Use tag filtering if provided
            if tags:
                tools_dict = self.get_all_tools(tags)
                tools_to_format = list(tools_dict.values())
            else:
                tools_to_format = list(self.tools.values())
        else:
            tools_to_format = [self.tools[name] for name in tool_names if name in self.tools]
        
        # Convert tools to dicts
        tool_dicts = [tool.to_dict() for tool in tools_to_format]
        
        return formatter.format_tools(tool_dicts)
    
    def parse_tool_call(self, response: str, format_type: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Parse a tool call from an LLM response.
        
        Args:
            response: The LLM response string.
            format_type: Format type to use for parsing. If None, uses the default.
            
        Returns:
            Parsed tool call as a dictionary or None if no tool call found.
        """
        formatter = self.formatter
        if format_type and format_type != self.format_type:
            formatter = FormatterFactory.get_formatter(format_type)
        
        return formatter.parse_tool_call(response)
    
    def to_qwen_format(self, tool_names: Optional[List[str]] = None, tags: Optional[List[str]] = None) -> str:
        """
        Convert tool definitions to Qwen XML format.
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools (or filtered by tags).
            tags: Optional list of tags to filter tools by.
        
        Returns:
            Tools in Qwen XML format as a string.
        """
        return self.format_tools(tool_names, 'qwen', tags)
    
    def to_openai_format(self, tool_names: Optional[List[str]] = None, tags: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Convert tool definitions to OpenAI-compatible format.
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools (or filtered by tags).
            tags: Optional list of tags to filter tools by.
        
        Returns:
            List of tools in OpenAI format.
        """
        return self.format_tools(tool_names, 'openai', tags)
    
    def to_anthropic_format(self, tool_names: Optional[List[str]] = None, tags: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Convert tool definitions to Anthropic Claude format.
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools (or filtered by tags).
            tags: Optional list of tags to filter tools by.
        
        Returns:
            List of tools in Anthropic format.
        """
        return self.format_tools(tool_names, 'anthropic', tags)
    
    def to_llama_format(self, tool_names: Optional[List[str]] = None, tags: Optional[List[str]] = None) -> str:
        """
        Convert tool definitions to Llama text format.
        
        Args:
            tool_names: List of specific tool names to convert. 
                       If None, converts all tools (or filtered by tags).
            tags: Optional list of tags to filter tools by.
        
        Returns:
            Tools in Llama text format.
        """
        return self.format_tools(tool_names, 'llama', tags)
    
    def validate_tool_call(self, tool_name: str, parameters: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate that a tool call has the required parameters.
        
        Args:
            tool_name: Name of the tool to validate.
            parameters: Parameters provided for the tool call.
        
        Returns:
            Tuple of (is_valid, error_message).
        """
        tool = self.get_tool(tool_name)
        if not tool:
            return False, f"Tool '{tool_name}' not found"
        
        return tool.validate_params(parameters)
    
    def get_tool_example(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get the example usage for a specific tool.
        
        Args:
            tool_name: Name of the tool.
        
        Returns:
            Example usage dictionary or None if not found.
        """
        tool = self.get_tool(tool_name)
        if tool:
            return tool.get_example_usage()
        return None
    
    def add_tool(self, tool: Tool) -> bool:
        """
        Add a new tool instance.
        
        Args:
            tool: The tool instance to add.
        
        Returns:
            True if successful, False otherwise.
        """
        try:
            if not isinstance(tool, Tool):
                self.logger.log_error("Invalid tool: must be a Tool instance", context="tools_add")
                return False
            
            self.tools[tool.name] = tool
            self.logger.log_system_event(f"Added tool '{tool.name}'")
            return True
            
        except Exception as e:
            self.logger.log_error(f"Error adding tool: {e}", context="tools_add")
            return False
    
    def remove_tool(self, tool_name: str) -> bool:
        """
        Remove a tool.
        
        Args:
            tool_name: Name of the tool to remove.
        
        Returns:
            True if successful, False otherwise.
        """
        if tool_name not in self.tools:
            return False
        
        del self.tools[tool_name]
        self.logger.log_system_event(f"Removed tool '{tool_name}'")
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
            format_name: Format to export to ('qwen', 'openai', 'anthropic', 'llama').
            output_file: Path to save the exported tools.
            tool_names: Specific tools to export, or None for all.
        
        Returns:
            True if successful, False otherwise.
        """
        try:
            formatted_tools = self.format_tools(tool_names, format_name)
            
            with open(output_file, 'w') as f:
                if isinstance(formatted_tools, str):
                    f.write(formatted_tools)
                else:
                    json.dump(formatted_tools, f, indent=2)
            
            tool_count = len(tool_names) if tool_names else len(self.tools)
            self.logger.log_system_event(
                f"Exported {tool_count} tools to {output_file} in {format_name} format"
            )
            return True
            
        except Exception as e:
            self.logger.log_error(f"Error exporting tools: {e}", context="tools_export")
            return False
    
    def set_format_type(self, format_type: str) -> None:
        """
        Set the default format type for the manager.
        
        Args:
            format_type: The format type ('qwen', 'openai', 'anthropic', 'llama').
        """
        self.format_type = format_type
        self.formatter = FormatterFactory.get_formatter(format_type)
        self.logger.log_system_event(f"Set default format type to: {format_type}")