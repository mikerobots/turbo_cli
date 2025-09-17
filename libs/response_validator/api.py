"""
Response Validator API

Validates LLM response tool calls against available tools in a ToolsManager.
Ensures tool calls are valid before execution.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum

from libs.common_types import Response, ToolCall
from libs.tools import ToolsManager, Tool, Parameter


class ValidationLevel(Enum):
    """Validation strictness levels"""
    STRICT = "strict"      # All parameters must match exactly
    NORMAL = "normal"      # Required params must be present, types checked
    LENIENT = "lenient"    # Only check if tool exists


class ValidationType(Enum):
    """Types of validation errors"""
    TOOL_NOT_FOUND = "tool_not_found"
    MISSING_REQUIRED_PARAM = "missing_required_param"
    INVALID_PARAM_TYPE = "invalid_param_type"
    INVALID_PARAM_VALUE = "invalid_param_value"
    EXTRA_PARAM = "extra_param"
    CONSTRAINT_VIOLATION = "constraint_violation"


@dataclass
class ValidationError:
    """
    Represents a validation error for a tool call

    Attributes:
        tool_name: Name of the tool with the error
        error_type: Type of validation error
        message: Human-readable error message
        param_name: Parameter name if applicable
        expected: Expected value/type if applicable
        actual: Actual value/type if applicable
    """
    tool_name: str
    error_type: ValidationType
    message: str
    param_name: Optional[str] = None
    expected: Any = None
    actual: Any = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'tool_name': self.tool_name,
            'error_type': self.error_type.value,
            'message': self.message,
            'param_name': self.param_name,
            'expected': self.expected,
            'actual': self.actual
        }


@dataclass
class ValidationResult:
    """
    Result of validating a response

    Attributes:
        is_valid: Whether all tool calls are valid
        errors: List of validation errors found
        warnings: List of non-critical issues
        validated_calls: Tool calls that passed validation
        failed_calls: Tool calls that failed validation
    """
    is_valid: bool
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    validated_calls: List[ToolCall] = field(default_factory=list)
    failed_calls: List[ToolCall] = field(default_factory=list)

    def get_error_summary(self) -> str:
        """Get a human-readable summary of errors"""
        if self.is_valid:
            return "All tool calls are valid"

        summary = []
        for error in self.errors:
            summary.append(f"• {error.message}")

        return "Validation errors:\n" + "\n".join(summary)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'is_valid': self.is_valid,
            'errors': [e.to_dict() for e in self.errors],
            'warnings': [w.to_dict() for w in self.warnings],
            'validated_calls': [c.to_dict() for c in self.validated_calls],
            'failed_calls': [c.to_dict() for c in self.failed_calls],
            'summary': self.get_error_summary()
        }


class ResponseValidator:
    """
    Validates LLM response tool calls against available tools

    Example:
        >>> from libs.tools import ToolsManager
        >>> from libs.common_types import Response, ToolCall
        >>>
        >>> manager = ToolsManager()
        >>> validator = ResponseValidator(manager)
        >>>
        >>> response = Response(
        ...     text="I'll calculate that.",
        ...     tool_calls=[
        ...         ToolCall(function="calculate", parameters={"expression": "2+2"})
        ...     ]
        ... )
        >>>
        >>> result = validator.validate(response)
        >>> if result.is_valid:
        ...     print("All tool calls valid!")
        >>> else:
        ...     print(result.get_error_summary())
    """

    def __init__(
        self,
        tools_manager: ToolsManager,
        level: ValidationLevel = ValidationLevel.NORMAL,
        auto_fix: bool = False
    ):
        """
        Initialize the validator

        Args:
            tools_manager: ToolsManager instance with loaded tools
            level: Validation strictness level
            auto_fix: Whether to attempt auto-fixing minor issues
        """
        self.tools_manager = tools_manager
        self.level = level
        self.auto_fix = auto_fix

    def validate(self, response: Response) -> ValidationResult:
        """
        Validate all tool calls in a response

        Args:
            response: Response object containing tool calls

        Returns:
            ValidationResult with details about validation
        """
        result = ValidationResult(is_valid=True)

        if not response.tool_calls:
            return result

        for tool_call in response.tool_calls:
            call_result = self.validate_tool_call(tool_call)

            if call_result.is_valid:
                result.validated_calls.append(tool_call)
            else:
                result.is_valid = False
                result.failed_calls.append(tool_call)
                result.errors.extend(call_result.errors)

            # Always extend warnings, even for valid calls
            result.warnings.extend(call_result.warnings)

        return result

    def validate_tool_call(self, tool_call: ToolCall) -> ValidationResult:
        """
        Validate a single tool call

        Args:
            tool_call: ToolCall to validate

        Returns:
            ValidationResult for this specific call
        """
        result = ValidationResult(is_valid=True)

        # Check if tool exists
        tool = self.tools_manager.get_tool(tool_call.function)
        if not tool:
            result.is_valid = False
            result.errors.append(ValidationError(
                tool_name=tool_call.function,
                error_type=ValidationType.TOOL_NOT_FOUND,
                message=f"Tool '{tool_call.function}' not found. Available tools: {', '.join(self.tools_manager.list_tools())}"
            ))
            return result

        # Validate based on level
        if self.level == ValidationLevel.LENIENT:
            # Only check that tool exists
            return result

        # Use ToolsManager's validate_tool_parameters which includes custom validators
        is_valid, error_msg = self.tools_manager.validate_tool_parameters(
            tool_call.function,
            tool_call.parameters
        )

        if not is_valid:
            result.is_valid = False
            # Parse the error message to determine the type
            if "cd" in error_msg.lower() and "blocked" in error_msg.lower():
                error_type = ValidationType.CONSTRAINT_VIOLATION
            elif "outside allowed directory" in error_msg.lower():
                error_type = ValidationType.CONSTRAINT_VIOLATION
            elif "missing required" in error_msg.lower():
                error_type = ValidationType.MISSING_REQUIRED_PARAM
            elif "type" in error_msg.lower():
                error_type = ValidationType.INVALID_PARAM_TYPE
            else:
                error_type = ValidationType.INVALID_PARAM_VALUE

            result.errors.append(ValidationError(
                tool_name=tool_call.function,
                error_type=error_type,
                message=error_msg
            ))
        else:
            # Do additional validation for NORMAL level
            if self.level == ValidationLevel.NORMAL:
                param_errors = self._validate_parameters(tool, tool_call.parameters)
                if param_errors:
                    result.is_valid = False
                    result.errors.extend(param_errors)

        # Check for extra parameters in STRICT mode
        if self.level == ValidationLevel.STRICT:
            extra_warnings = self._check_extra_parameters(tool, tool_call.parameters)
            if extra_warnings:
                result.warnings.extend(extra_warnings)

        return result

    def _validate_parameters(
        self,
        tool: Tool,
        params: Dict[str, Any]
    ) -> List[ValidationError]:
        """
        Validate tool parameters

        Args:
            tool: Tool definition
            params: Provided parameters

        Returns:
            List of validation errors
        """
        errors = []

        # Check required parameters
        for param_name in tool.required_params:
            if param_name not in params:
                errors.append(ValidationError(
                    tool_name=tool.name,
                    error_type=ValidationType.MISSING_REQUIRED_PARAM,
                    message=f"Missing required parameter '{param_name}' for tool '{tool.name}'",
                    param_name=param_name
                ))

        # Check parameter types and constraints
        for param_def in tool.parameters:
            if param_def.name in params:
                value = params[param_def.name]

                # Type checking
                type_error = self._check_type(param_def, value)
                if type_error:
                    errors.append(type_error)
                    continue

                # Constraint checking
                constraint_errors = self._check_constraints(tool.name, param_def, value)
                errors.extend(constraint_errors)

        return errors

    def _check_type(self, param: Parameter, value: Any) -> Optional[ValidationError]:
        """
        Check if value matches expected parameter type

        Args:
            param: Parameter definition
            value: Provided value

        Returns:
            ValidationError if type mismatch, None otherwise
        """
        expected_type = param.type.lower()

        # Type mapping
        type_map = {
            'string': str,
            'str': str,
            'integer': int,
            'int': int,
            'number': (int, float),
            'float': float,
            'boolean': bool,
            'bool': bool,
            'array': list,
            'list': list,
            'object': dict,
            'dict': dict,
            'any': object
        }

        if expected_type == 'any':
            return None

        expected_python_type = type_map.get(expected_type)
        if not expected_python_type:
            return None  # Unknown type, skip validation

        if not isinstance(value, expected_python_type):
            # Try auto-fix if enabled
            if self.auto_fix:
                fixed_value = self._try_fix_type(value, expected_python_type)
                if fixed_value is not None:
                    return None  # Fixed successfully

            return ValidationError(
                tool_name=param.name,
                error_type=ValidationType.INVALID_PARAM_TYPE,
                message=f"Parameter '{param.name}' expects {expected_type}, got {type(value).__name__}",
                param_name=param.name,
                expected=expected_type,
                actual=type(value).__name__
            )

        return None

    def _try_fix_type(self, value: Any, expected_type: Union[type, tuple]) -> Any:
        """
        Attempt to convert value to expected type

        Args:
            value: Value to convert
            expected_type: Target type or tuple of types

        Returns:
            Converted value or None if conversion failed
        """
        try:
            # Handle tuple of types (like (int, float))
            if isinstance(expected_type, tuple):
                for t in expected_type:
                    result = self._try_fix_type(value, t)
                    if result is not None:
                        return result
                return None

            if expected_type == bool:
                if isinstance(value, str):
                    return value.lower() in ('true', 'yes', '1')
                return bool(value)
            elif expected_type == int:
                return int(value)
            elif expected_type == float:
                return float(value)
            elif expected_type == str:
                return str(value)
            elif expected_type == list:
                if isinstance(value, str):
                    import json
                    return json.loads(value)
            elif expected_type == dict:
                if isinstance(value, str):
                    import json
                    return json.loads(value)
        except:
            pass

        return None

    def _check_constraints(
        self,
        tool_name: str,
        param: Parameter,
        value: Any
    ) -> List[ValidationError]:
        """
        Check parameter constraints

        Args:
            tool_name: Name of the tool
            param: Parameter definition
            value: Provided value

        Returns:
            List of constraint violation errors
        """
        errors = []

        # Enum constraint
        if param.enum and value not in param.enum:
            errors.append(ValidationError(
                tool_name=tool_name,
                error_type=ValidationType.CONSTRAINT_VIOLATION,
                message=f"Parameter '{param.name}' must be one of {param.enum}, got '{value}'",
                param_name=param.name,
                expected=param.enum,
                actual=value
            ))

        # Numeric constraints
        if isinstance(value, (int, float)):
            if param.minimum is not None and value < param.minimum:
                errors.append(ValidationError(
                    tool_name=tool_name,
                    error_type=ValidationType.CONSTRAINT_VIOLATION,
                    message=f"Parameter '{param.name}' must be >= {param.minimum}, got {value}",
                    param_name=param.name,
                    expected=f">= {param.minimum}",
                    actual=value
                ))

            if param.maximum is not None and value > param.maximum:
                errors.append(ValidationError(
                    tool_name=tool_name,
                    error_type=ValidationType.CONSTRAINT_VIOLATION,
                    message=f"Parameter '{param.name}' must be <= {param.maximum}, got {value}",
                    param_name=param.name,
                    expected=f"<= {param.maximum}",
                    actual=value
                ))

        # String length constraint
        if isinstance(value, str) and param.min_length is not None:
            if len(value) < param.min_length:
                errors.append(ValidationError(
                    tool_name=tool_name,
                    error_type=ValidationType.CONSTRAINT_VIOLATION,
                    message=f"Parameter '{param.name}' must be at least {param.min_length} characters",
                    param_name=param.name,
                    expected=f"length >= {param.min_length}",
                    actual=f"length = {len(value)}"
                ))

        # Array length constraint
        if isinstance(value, list) and param.min_items is not None:
            if len(value) < param.min_items:
                errors.append(ValidationError(
                    tool_name=tool_name,
                    error_type=ValidationType.CONSTRAINT_VIOLATION,
                    message=f"Parameter '{param.name}' must have at least {param.min_items} items",
                    param_name=param.name,
                    expected=f"items >= {param.min_items}",
                    actual=f"items = {len(value)}"
                ))

        return errors

    def _check_extra_parameters(
        self,
        tool: Tool,
        params: Dict[str, Any]
    ) -> List[ValidationError]:
        """
        Check for extra parameters not defined in tool

        Args:
            tool: Tool definition
            params: Provided parameters

        Returns:
            List of warnings about extra parameters
        """
        warnings = []
        defined_params = {p.name for p in tool.parameters}

        for param_name in params:
            if param_name not in defined_params:
                warnings.append(ValidationError(
                    tool_name=tool.name,
                    error_type=ValidationType.EXTRA_PARAM,
                    message=f"Unknown parameter '{param_name}' for tool '{tool.name}'",
                    param_name=param_name
                ))

        return warnings

    def fix_tool_call(
        self,
        tool_call: ToolCall,
        fix_types: bool = True,
        add_defaults: bool = True
    ) -> Tuple[ToolCall, List[str]]:
        """
        Attempt to fix common issues in a tool call

        Args:
            tool_call: Tool call to fix
            fix_types: Whether to fix type mismatches
            add_defaults: Whether to add default values for missing optional params

        Returns:
            Tuple of (fixed tool call, list of fixes applied)
        """
        fixes = []
        tool = self.tools_manager.get_tool(tool_call.function)

        if not tool:
            return tool_call, ["Tool not found, cannot fix"]

        fixed_params = tool_call.parameters.copy()

        # Fix type mismatches
        if fix_types:
            for param_def in tool.parameters:
                if param_def.name in fixed_params:
                    value = fixed_params[param_def.name]
                    type_error = self._check_type(param_def, value)

                    if type_error:
                        expected_type = self._get_python_type(param_def.type)
                        fixed_value = self._try_fix_type(value, expected_type)

                        if fixed_value is not None:
                            fixed_params[param_def.name] = fixed_value
                            fixes.append(f"Fixed type for '{param_def.name}': {type(value).__name__} -> {param_def.type}")

        # Add defaults for missing optional parameters
        if add_defaults:
            for param_def in tool.parameters:
                if (param_def.name not in fixed_params and
                    not param_def.required and
                    param_def.default is not None):
                    fixed_params[param_def.name] = param_def.default
                    fixes.append(f"Added default value for '{param_def.name}': {param_def.default}")

        fixed_call = ToolCall(
            function=tool_call.function,
            parameters=fixed_params,
            raw=getattr(tool_call, 'raw', None)
        )

        return fixed_call, fixes

    def _get_python_type(self, type_str: str) -> type:
        """Get Python type from string type name"""
        type_map = {
            'string': str, 'str': str,
            'integer': int, 'int': int,
            'number': float, 'float': float,
            'boolean': bool, 'bool': bool,
            'array': list, 'list': list,
            'object': dict, 'dict': dict
        }
        return type_map.get(type_str.lower(), str)


# Convenience functions

def validate_response(
    response: Response,
    tools_manager: Optional[ToolsManager] = None,
    level: ValidationLevel = ValidationLevel.NORMAL
) -> ValidationResult:
    """
    Validate a response's tool calls

    Args:
        response: Response to validate
        tools_manager: Optional ToolsManager (creates one if None)
        level: Validation strictness level

    Returns:
        ValidationResult with validation details

    Example:
        >>> from libs.common_types import Response, ToolCall
        >>> response = Response(
        ...     text="Calculating...",
        ...     tool_calls=[ToolCall(function="calculate", parameters={"expression": "2+2"})]
        ... )
        >>> result = validate_response(response)
        >>> print(result.is_valid)
    """
    if tools_manager is None:
        tools_manager = ToolsManager()

    validator = ResponseValidator(tools_manager, level)
    return validator.validate(response)


def validate_tool_call(
    tool_call: ToolCall,
    tools_manager: Optional[ToolsManager] = None,
    level: ValidationLevel = ValidationLevel.NORMAL
) -> ValidationResult:
    """
    Validate a single tool call

    Args:
        tool_call: Tool call to validate
        tools_manager: Optional ToolsManager
        level: Validation strictness level

    Returns:
        ValidationResult for the tool call

    Example:
        >>> from libs.common_types import ToolCall
        >>> call = ToolCall(function="read_file", parameters={"file_path": "/tmp/test.txt"})
        >>> result = validate_tool_call(call)
        >>> if not result.is_valid:
        ...     print(result.get_error_summary())
    """
    if tools_manager is None:
        tools_manager = ToolsManager()

    validator = ResponseValidator(tools_manager, level)
    return validator.validate_tool_call(tool_call)


def fix_tool_calls(
    response: Response,
    tools_manager: Optional[ToolsManager] = None
) -> Tuple[Response, List[str]]:
    """
    Attempt to fix common issues in a response's tool calls

    Args:
        response: Response with tool calls to fix
        tools_manager: Optional ToolsManager

    Returns:
        Tuple of (fixed response, list of all fixes applied)

    Example:
        >>> # Response with type mismatch
        >>> response = Response(
        ...     text="Reading file",
        ...     tool_calls=[ToolCall(function="read_file", parameters={"file_path": 123})]
        ... )
        >>> fixed_response, fixes = fix_tool_calls(response)
        >>> print(fixes)  # ["Fixed type for 'file_path': int -> string"]
    """
    if tools_manager is None:
        tools_manager = ToolsManager()

    validator = ResponseValidator(tools_manager, auto_fix=True)
    all_fixes = []
    fixed_calls = []

    for tool_call in response.tool_calls:
        fixed_call, fixes = validator.fix_tool_call(tool_call)
        fixed_calls.append(fixed_call)
        all_fixes.extend(fixes)

    fixed_response = Response(
        text=response.text,
        tool_calls=fixed_calls,
        raw_response=getattr(response, 'raw_response', '')
    )

    return fixed_response, all_fixes


# Export public API
__all__ = [
    # Main class
    'ResponseValidator',

    # Enums
    'ValidationLevel',
    'ValidationType',

    # Data classes
    'ValidationError',
    'ValidationResult',

    # Convenience functions
    'validate_response',
    'validate_tool_call',
    'fix_tool_calls'
]