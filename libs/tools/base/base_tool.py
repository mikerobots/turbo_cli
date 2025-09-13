"""
Base Tool class for all tools in the system.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field


@dataclass
class Parameter:
    """Represents a tool parameter."""
    name: str
    type: str
    description: str
    required: bool = False
    default: Any = None
    enum: Optional[List[str]] = None
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    items: Optional[Dict[str, Any]] = None
    properties: Optional[Dict[str, Any]] = None
    min_items: Optional[int] = None
    min_length: Optional[int] = None


class Tool(ABC):
    """Abstract base class for all tools."""
    
    def __init__(self):
        """Initialize the tool."""
        self.name = self.get_name()
        self.description = self.get_description()
        self.parameters = self.get_parameters()
        self.required_params = self.get_required_params()
        self.example_usage = self.get_example_usage()
        self.tags = self.get_tags()
    
    @abstractmethod
    def get_name(self) -> str:
        """Get the tool name."""
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        """Get the tool description."""
        pass
    
    @abstractmethod
    def get_parameters(self) -> List[Parameter]:
        """Get the list of parameters for this tool."""
        pass
    
    def get_required_params(self) -> List[str]:
        """Get the list of required parameter names."""
        return [p.name for p in self.get_parameters() if p.required]
    
    def get_example_usage(self) -> Optional[Dict[str, Any]]:
        """Get example usage for the tool. Override if needed."""
        return None
    
    def get_tags(self) -> List[str]:
        """
        Get the list of tags for this tool.
        Tags are used to group tools and selectively load them.
        Default is ['base'] for all tools.
        Override to add custom tags.
        """
        return ['base']
    
    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """
        Execute the tool with the given parameters.
        
        Args:
            **kwargs: Parameters for the tool execution.
            
        Returns:
            The result of the tool execution.
        """
        pass
    
    def validate_params(self, params: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate the provided parameters.
        
        Args:
            params: Parameters to validate.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        # Check required parameters
        missing = []
        for param_name in self.required_params:
            if param_name not in params:
                missing.append(param_name)
        
        if missing:
            return False, f"Missing required parameters: {', '.join(missing)}"
        
        # Validate parameter types and constraints
        for param in self.parameters:
            if param.name in params:
                value = params[param.name]
                
                # Check enum values
                if param.enum and value not in param.enum:
                    return False, f"Parameter '{param.name}' must be one of: {param.enum}"
                
                # Check numeric constraints
                if param.minimum is not None and isinstance(value, (int, float)):
                    if value < param.minimum:
                        return False, f"Parameter '{param.name}' must be >= {param.minimum}"
                
                if param.maximum is not None and isinstance(value, (int, float)):
                    if value > param.maximum:
                        return False, f"Parameter '{param.name}' must be <= {param.maximum}"
                
                # Check string length
                if param.min_length is not None and isinstance(value, str):
                    if len(value) < param.min_length:
                        return False, f"Parameter '{param.name}' must have at least {param.min_length} characters"
                
                # Check array constraints
                if param.min_items is not None and isinstance(value, list):
                    if len(value) < param.min_items:
                        return False, f"Parameter '{param.name}' must have at least {param.min_items} items"
        
        return True, None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the tool to a dictionary representation."""
        params_dict = {
            "type": "object",
            "properties": {},
            "required": self.required_params
        }
        
        for param in self.parameters:
            param_def = {
                "type": param.type,
                "description": param.description
            }
            
            if param.default is not None:
                param_def["default"] = param.default
            if param.enum:
                param_def["enum"] = param.enum
            if param.minimum is not None:
                param_def["minimum"] = param.minimum
            if param.maximum is not None:
                param_def["maximum"] = param.maximum
            if param.items:
                param_def["items"] = param.items
            if param.properties:
                param_def["properties"] = param.properties
            if param.min_length is not None:
                param_def["minLength"] = param.min_length
            
            params_dict["properties"][param.name] = param_def
        
        tool_dict = {
            "name": self.name,
            "description": self.description,
            "parameters": params_dict,
            "tags": self.tags
        }
        
        if self.example_usage:
            tool_dict["example_usage"] = self.example_usage
        
        return tool_dict