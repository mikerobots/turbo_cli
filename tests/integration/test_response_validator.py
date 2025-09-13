#!/usr/bin/env python3
"""
Integration test for response_validator library

Tests validation of tool calls against ToolsManager definitions.
"""

import sys
import unittest
from pathlib import Path
from typing import Dict, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from libs.response_validator import (
    ResponseValidator,
    ValidationLevel,
    ValidationType,
    ValidationError,
    ValidationResult,
    validate_response,
    validate_tool_call,
    fix_tool_calls
)
from libs.common_types import Response, ToolCall
from libs.tools import ToolsManager, Tool, Parameter


# Create mock tools for testing
class MockCalculateTool(Tool):
    def get_name(self) -> str:
        return "calculate"

    def get_description(self) -> str:
        return "Perform mathematical calculations"

    def get_parameters(self):
        return [
            Parameter(
                name="expression",
                type="string",
                description="Mathematical expression to evaluate",
                required=True,
                min_length=1
            ),
            Parameter(
                name="precision",
                type="integer",
                description="Decimal precision",
                required=False,
                default=2,
                minimum=0,
                maximum=10
            )
        ]

    def get_tags(self):
        return ["math", "utility"]

    async def execute(self, **kwargs):
        return {"result": eval(kwargs["expression"])}


class MockFileTool(Tool):
    def get_name(self) -> str:
        return "read_file"

    def get_description(self) -> str:
        return "Read a file from disk"

    def get_parameters(self):
        return [
            Parameter(
                name="file_path",
                type="string",
                description="Path to file",
                required=True
            ),
            Parameter(
                name="encoding",
                type="string",
                description="File encoding",
                required=False,
                default="utf-8",
                enum=["utf-8", "ascii", "latin-1"]
            )
        ]

    async def execute(self, **kwargs):
        return {"content": "file content"}


class TestResponseValidator(unittest.TestCase):
    """Test ResponseValidator functionality"""

    def setUp(self):
        """Set up test fixtures"""
        # Create a mock ToolsManager
        self.tools_manager = ToolsManager()

        # Manually add mock tools
        self.tools_manager.tools = {
            "calculate": MockCalculateTool(),
            "read_file": MockFileTool()
        }

        self.validator = ResponseValidator(self.tools_manager)

    # Basic validation tests

    def test_valid_tool_call(self):
        """Test validation of a valid tool call"""
        response = Response(
            text="Calculating the result",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={"expression": "2 + 2"}
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.errors), 0)
        self.assertEqual(len(result.validated_calls), 1)
        self.assertEqual(len(result.failed_calls), 0)

    def test_tool_not_found(self):
        """Test validation when tool doesn't exist"""
        response = Response(
            text="Using unknown tool",
            tool_calls=[
                ToolCall(
                    function="unknown_tool",
                    parameters={"param": "value"}
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(result.errors[0].error_type, ValidationType.TOOL_NOT_FOUND)
        self.assertIn("not found", result.errors[0].message)

    def test_missing_required_parameter(self):
        """Test validation with missing required parameter"""
        response = Response(
            text="Reading file",
            tool_calls=[
                ToolCall(
                    function="read_file",
                    parameters={}  # Missing required 'file_path'
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(result.errors[0].error_type, ValidationType.MISSING_REQUIRED_PARAM)
        self.assertEqual(result.errors[0].param_name, "file_path")

    def test_optional_parameter_allowed(self):
        """Test that optional parameters can be omitted"""
        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={"expression": "10 / 3"}  # No precision param
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.errors), 0)

    # Type validation tests

    def test_invalid_parameter_type(self):
        """Test validation with wrong parameter type"""
        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={
                        "expression": "2 + 2",
                        "precision": "five"  # Should be integer
                    }
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(result.errors[0].error_type, ValidationType.INVALID_PARAM_TYPE)
        self.assertEqual(result.errors[0].param_name, "precision")

    # Constraint validation tests

    def test_enum_constraint_violation(self):
        """Test validation with invalid enum value"""
        response = Response(
            text="Reading file",
            tool_calls=[
                ToolCall(
                    function="read_file",
                    parameters={
                        "file_path": "/tmp/test.txt",
                        "encoding": "utf-16"  # Not in enum
                    }
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(result.errors[0].error_type, ValidationType.CONSTRAINT_VIOLATION)
        self.assertIn("must be one of", result.errors[0].message)

    def test_minimum_constraint_violation(self):
        """Test validation with value below minimum"""
        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={
                        "expression": "2 + 2",
                        "precision": -1  # Below minimum of 0
                    }
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(result.errors[0].error_type, ValidationType.CONSTRAINT_VIOLATION)
        self.assertIn("must be >=", result.errors[0].message)

    def test_maximum_constraint_violation(self):
        """Test validation with value above maximum"""
        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={
                        "expression": "2 + 2",
                        "precision": 20  # Above maximum of 10
                    }
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(result.errors[0].error_type, ValidationType.CONSTRAINT_VIOLATION)
        self.assertIn("must be <=", result.errors[0].message)

    def test_min_length_constraint(self):
        """Test validation with string too short"""
        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={
                        "expression": ""  # Empty string, min_length=1
                    }
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(result.errors[0].error_type, ValidationType.CONSTRAINT_VIOLATION)
        self.assertIn("at least", result.errors[0].message)

    # Validation level tests

    def test_lenient_validation(self):
        """Test lenient validation only checks tool existence"""
        validator = ResponseValidator(self.tools_manager, level=ValidationLevel.LENIENT)

        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={
                        "wrong_param": "value",  # Wrong param name
                        "precision": "not_int"   # Wrong type
                    }
                )
            ]
        )

        result = validator.validate(response)
        self.assertTrue(result.is_valid)  # Lenient mode only checks tool exists

    def test_strict_validation(self):
        """Test strict validation warns about extra parameters"""
        validator = ResponseValidator(self.tools_manager, level=ValidationLevel.STRICT)

        response = Response(
            text="Calculating",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={
                        "expression": "2 + 2",
                        "extra_param": "value"  # Not defined in tool
                    }
                )
            ]
        )

        result = validator.validate(response)
        self.assertTrue(result.is_valid)  # Still valid but has warnings
        self.assertEqual(len(result.warnings), 1)
        self.assertEqual(result.warnings[0].error_type, ValidationType.EXTRA_PARAM)

    # Multiple tool calls

    def test_multiple_tool_calls(self):
        """Test validation with multiple tool calls"""
        response = Response(
            text="Doing multiple things",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={"expression": "2 + 2"}
                ),
                ToolCall(
                    function="read_file",
                    parameters={"file_path": "/tmp/test.txt"}
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.validated_calls), 2)

    def test_mixed_valid_invalid_calls(self):
        """Test with mix of valid and invalid tool calls"""
        response = Response(
            text="Mixed calls",
            tool_calls=[
                ToolCall(
                    function="calculate",
                    parameters={"expression": "2 + 2"}
                ),
                ToolCall(
                    function="invalid_tool",
                    parameters={}
                ),
                ToolCall(
                    function="read_file",
                    parameters={}  # Missing required param
                )
            ]
        )

        result = self.validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(len(result.validated_calls), 1)
        self.assertEqual(len(result.failed_calls), 2)
        self.assertEqual(len(result.errors), 2)

    # Auto-fix tests

    def test_auto_fix_type_conversion(self):
        """Test auto-fixing type mismatches"""
        # Don't use auto_fix in validator since fix_tool_call has its own parameters
        validator = ResponseValidator(self.tools_manager)

        tool_call = ToolCall(
            function="calculate",
            parameters={
                "expression": "2 + 2",
                "precision": "5"  # String instead of int
            }
        )

        # fix_tool_call with fix_types=True (default) should convert the type
        fixed_call, fixes = validator.fix_tool_call(tool_call, fix_types=True)
        self.assertEqual(fixed_call.parameters["precision"], 5)  # Should be converted to int
        self.assertGreater(len(fixes), 0)
        self.assertIn("Fixed type", fixes[0])

    def test_auto_fix_add_defaults(self):
        """Test adding default values for missing optional params"""
        validator = ResponseValidator(self.tools_manager)

        tool_call = ToolCall(
            function="read_file",
            parameters={"file_path": "/tmp/test.txt"}
        )

        fixed_call, fixes = validator.fix_tool_call(
            tool_call,
            add_defaults=True
        )
        self.assertEqual(fixed_call.parameters["encoding"], "utf-8")
        self.assertIn("Added default value", fixes[0])

    # Error summary

    def test_error_summary(self):
        """Test error summary generation"""
        response = Response(
            text="Invalid calls",
            tool_calls=[
                ToolCall(function="unknown", parameters={}),
                ToolCall(function="calculate", parameters={})
            ]
        )

        result = self.validator.validate(response)
        summary = result.get_error_summary()
        self.assertIn("Tool 'unknown' not found", summary)
        self.assertIn("Missing required parameter", summary)

    # Convenience functions

    def test_validate_response_function(self):
        """Test validate_response convenience function"""
        response = Response(
            text="Test",
            tool_calls=[
                ToolCall(function="calculate", parameters={"expression": "1+1"})
            ]
        )

        result = validate_response(response, self.tools_manager)
        self.assertTrue(result.is_valid)

    def test_validate_tool_call_function(self):
        """Test validate_tool_call convenience function"""
        tool_call = ToolCall(
            function="read_file",
            parameters={"file_path": "/test.txt"}
        )

        result = validate_tool_call(tool_call, self.tools_manager)
        self.assertTrue(result.is_valid)

    def test_fix_tool_calls_function(self):
        """Test fix_tool_calls convenience function"""
        response = Response(
            text="Test",
            tool_calls=[
                ToolCall(
                    function="read_file",
                    parameters={"file_path": "/test.txt"}
                )
            ]
        )

        fixed_response, fixes = fix_tool_calls(response, self.tools_manager)
        self.assertEqual(len(fixed_response.tool_calls), 1)
        # Check if defaults were added
        if fixes:
            self.assertIn("default", fixes[0].lower())


def run_tests(verbose=True):
    """Run all response validator tests"""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestResponseValidator)

    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test response_validator library")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    args = parser.parse_args()

    success = run_tests(verbose=not args.quiet)
    sys.exit(0 if success else 1)