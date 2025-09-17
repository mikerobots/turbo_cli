#!/usr/bin/env python3
"""
Comprehensive Tool Testing Framework
Tests each tool through the simple_cli to ensure rock-solid tool calling.
"""

import sys
import json
import asyncio
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.logging_manager import create_logger, info, error, debug, LogLevel
from app.simple_cli import SimpleCLI


class TestStatus(Enum):
    """Test result status."""
    PASSED = "PASSED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    ERROR = "ERROR"


@dataclass
class TestCase:
    """Represents a single test case."""
    name: str
    tool_name: str
    prompt: str
    expected_function: str
    expected_params: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    validate_response: Optional[callable] = None
    tags: List[str] = field(default_factory=list)


@dataclass
class TestResult:
    """Result of a test execution."""
    test_case: TestCase
    status: TestStatus
    duration: float
    raw_response: str = ""
    parsed_tools: List[Dict] = field(default_factory=list)
    error_message: str = ""
    validation_message: str = ""


class ToolTestFramework:
    """Comprehensive framework for testing tool calling."""

    def __init__(self, debug_mode: bool = False):
        """Initialize the test framework."""
        self.debug_mode = debug_mode

        # Initialize logging
        create_logger("test_framework", level=LogLevel.INFO)
        create_logger("test_results", level=LogLevel.INFO)

        # Initialize CLI for testing
        self.cli = SimpleCLI(debug_mode=debug_mode)

        # Test results
        self.results: List[TestResult] = []

        # Test cases organized by category
        self.test_suites = {
            "basic_tools": self._create_basic_tool_tests(),
            "file_operations": self._create_file_operation_tests(),
            "edge_cases": self._create_edge_case_tests(),
            "complex_scenarios": self._create_complex_scenario_tests(),
            "malformed_inputs": self._create_malformed_input_tests(),
            "tool_chaining": self._create_tool_chaining_tests()
        }

    def _create_basic_tool_tests(self) -> List[TestCase]:
        """Create basic tool test cases."""
        return [
            TestCase(
                name="calculate_simple_math",
                tool_name="calculate",
                prompt="What is 25 + 17?",
                expected_function="calculate",
                expected_params={"expression": "25 + 17"},
                description="Test simple mathematical calculation",
                tags=["basic", "calculate"]
            ),
            TestCase(
                name="calculate_complex_expression",
                tool_name="calculate",
                prompt="Calculate the result of (10 * 5) + (30 / 2) - 8",
                expected_function="calculate",
                expected_params={"expression": "(10 * 5) + (30 / 2) - 8"},
                description="Test complex mathematical expression",
                tags=["basic", "calculate"]
            ),
            TestCase(
                name="save_memory_simple",
                tool_name="save_memory",
                prompt="Remember this for later: The project deadline is December 15th",
                expected_function="save_memory",
                expected_params={"key": "*", "value": "*"},  # * means any value is acceptable
                description="Test memory saving functionality",
                tags=["basic", "memory"]
            ),
            TestCase(
                name="list_directory_current",
                tool_name="list_directory",
                prompt="List all files in the current directory",
                expected_function="list_directory",
                expected_params={"path": "."},
                description="Test directory listing",
                tags=["basic", "filesystem"]
            )
        ]

    def _create_file_operation_tests(self) -> List[TestCase]:
        """Create file operation test cases."""
        return [
            TestCase(
                name="read_file_simple",
                tool_name="read_file",
                prompt="Read the contents of the config.json file",
                expected_function="read_file",
                expected_params={"file_path": "config.json"},
                description="Test reading a file",
                tags=["file", "read"]
            ),
            TestCase(
                name="write_file_test",
                tool_name="write_file",
                prompt="Create a file called test_output.txt in the tmp directory with the content 'Hello from tool test'",
                expected_function="write_file",
                expected_params={"file_path": "tmp/test_output.txt", "content": "*"},
                description="Test writing to a file",
                tags=["file", "write"]
            ),
            TestCase(
                name="search_file_content",
                tool_name="search_file_content",
                prompt="Search for files containing the word 'tool' in the libs directory",
                expected_function="search_file_content",
                expected_params={"pattern": "*tool*", "path": "libs"},
                description="Test file content search",
                tags=["file", "search"]
            ),
            TestCase(
                name="glob_pattern_search",
                tool_name="glob",
                prompt="Find all Python files in the libs/tools directory",
                expected_function="glob",
                expected_params={"pattern": "libs/tools/**/*.py"},
                description="Test glob pattern matching",
                tags=["file", "glob"]
            )
        ]

    def _create_edge_case_tests(self) -> List[TestCase]:
        """Create edge case test scenarios."""
        return [
            TestCase(
                name="empty_parameters",
                tool_name="list_directory",
                prompt="List the files",  # Vague prompt, should default to current directory
                expected_function="list_directory",
                expected_params={},
                description="Test tool call with implied parameters",
                tags=["edge", "parameters"]
            ),
            TestCase(
                name="special_characters_in_params",
                tool_name="calculate",
                prompt="What is 100 * (1 + 0.05)^10?",
                expected_function="calculate",
                expected_params={"expression": "*"},
                description="Test handling special characters in parameters",
                tags=["edge", "special_chars"]
            ),
            TestCase(
                name="long_parameter_value",
                tool_name="save_memory",
                prompt=f"Save this text: {'A' * 500}",
                expected_function="save_memory",
                expected_params={"key": "*", "value": "*"},
                description="Test handling long parameter values",
                tags=["edge", "long_input"]
            )
        ]

    def _create_complex_scenario_tests(self) -> List[TestCase]:
        """Create complex scenario test cases."""
        return [
            TestCase(
                name="conditional_tool_use",
                tool_name="multiple",
                prompt="If the config.json file exists, read it. Otherwise, tell me it doesn't exist.",
                expected_function="*",  # Could be read_file or none
                expected_params={},
                description="Test conditional tool usage",
                tags=["complex", "conditional"]
            ),
            TestCase(
                name="tool_with_analysis",
                tool_name="read_file",
                prompt="Read the README.md file and tell me how many sections it has",
                expected_function="read_file",
                expected_params={"file_path": "README.md"},
                description="Test tool use with analysis request",
                tags=["complex", "analysis"]
            )
        ]

    def _create_malformed_input_tests(self) -> List[TestCase]:
        """Create test cases for handling malformed inputs."""
        return [
            TestCase(
                name="ambiguous_tool_request",
                tool_name="ambiguous",
                prompt="Do something with the file test.txt",
                expected_function="*",
                expected_params={},
                description="Test handling of ambiguous tool requests",
                tags=["malformed", "ambiguous"]
            ),
            TestCase(
                name="invalid_file_path",
                tool_name="read_file",
                prompt="Read the file at /nonexistent/path/file.txt",
                expected_function="read_file",
                expected_params={"file_path": "/nonexistent/path/file.txt"},
                description="Test handling of invalid file paths",
                tags=["malformed", "invalid_path"]
            ),
            TestCase(
                name="missing_required_info",
                tool_name="write_file",
                prompt="Write a file",  # Missing file path and content
                expected_function="*",
                expected_params={},
                description="Test handling of missing required parameters",
                tags=["malformed", "missing_params"]
            )
        ]

    def _create_tool_chaining_tests(self) -> List[TestCase]:
        """Create test cases for tool chaining scenarios."""
        return [
            TestCase(
                name="sequential_tools",
                tool_name="multiple",
                prompt="First calculate 50 * 2, then save the result to memory with key 'calculation'",
                expected_function="*",
                expected_params={},
                description="Test sequential tool execution",
                tags=["chaining", "sequential"]
            ),
            TestCase(
                name="dependent_tools",
                tool_name="multiple",
                prompt="List the files in the libs directory, then read the first Python file you find",
                expected_function="*",
                expected_params={},
                description="Test dependent tool execution",
                tags=["chaining", "dependent"]
            )
        ]

    async def run_test_case(self, test_case: TestCase) -> TestResult:
        """Run a single test case."""
        info("test_framework", f"Running test: {test_case.name}")

        start_time = time.time()
        result = TestResult(test_case=test_case, status=TestStatus.PASSED, duration=0)

        try:
            # Mock the process_input to capture tool calls
            original_execute = self.cli._execute_tool_calls
            captured_tools = []

            async def mock_execute(tool_calls):
                captured_tools.extend(tool_calls)
                # Return mock results
                return [{"tool_call_id": f"test_{i}", "result": {"status": "mocked"}}
                       for i in range(len(tool_calls))]

            self.cli._execute_tool_calls = mock_execute

            # Process the prompt
            response = await self.cli.process_input(test_case.prompt)

            # Restore original method
            self.cli._execute_tool_calls = original_execute

            result.raw_response = response
            result.parsed_tools = captured_tools
            result.duration = time.time() - start_time

            # Validate the tool calls
            validation_passed = self._validate_tool_calls(
                test_case, captured_tools, result
            )

            if not validation_passed:
                result.status = TestStatus.FAILED

        except Exception as e:
            result.status = TestStatus.ERROR
            result.error_message = str(e)
            result.duration = time.time() - start_time
            error("test_framework", f"Test {test_case.name} errored: {e}")

        return result

    def _validate_tool_calls(
        self,
        test_case: TestCase,
        captured_tools: List[Dict],
        result: TestResult
    ) -> bool:
        """Validate that tool calls match expectations."""
        if test_case.expected_function == "*":
            # Any function is acceptable
            return True

        if not captured_tools:
            result.validation_message = "No tool calls captured"
            return False

        # Check if expected function was called
        found_expected = False
        for tool in captured_tools:
            func_name = tool.get("function", "")
            if func_name == test_case.expected_function:
                found_expected = True

                # Check parameters if specified
                if test_case.expected_params:
                    params = tool.get("parameters", {})
                    for key, expected_value in test_case.expected_params.items():
                        if expected_value == "*":
                            # Any value is acceptable
                            if key not in params:
                                result.validation_message = f"Missing parameter: {key}"
                                return False
                        else:
                            if params.get(key) != expected_value:
                                result.validation_message = (
                                    f"Parameter mismatch for {key}: "
                                    f"expected '{expected_value}', got '{params.get(key)}'"
                                )
                                return False
                break

        if not found_expected:
            result.validation_message = (
                f"Expected function '{test_case.expected_function}' not found. "
                f"Got: {[t.get('function') for t in captured_tools]}"
            )
            return False

        return True

    async def run_suite(self, suite_name: str) -> List[TestResult]:
        """Run a specific test suite."""
        if suite_name not in self.test_suites:
            error("test_framework", f"Unknown test suite: {suite_name}")
            return []

        info("test_framework", f"Running test suite: {suite_name}")
        suite_results = []

        for test_case in self.test_suites[suite_name]:
            result = await self.run_test_case(test_case)
            suite_results.append(result)
            self.results.append(result)

            # Brief pause between tests
            await asyncio.sleep(0.5)

        return suite_results

    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all test suites."""
        info("test_framework", "Starting comprehensive tool testing")

        all_results = {}
        for suite_name in self.test_suites:
            suite_results = await self.run_suite(suite_name)
            all_results[suite_name] = suite_results

        return self._generate_report()

    def _generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive test report."""
        total_tests = len(self.results)
        passed = sum(1 for r in self.results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in self.results if r.status == TestStatus.FAILED)
        errors = sum(1 for r in self.results if r.status == TestStatus.ERROR)
        skipped = sum(1 for r in self.results if r.status == TestStatus.SKIPPED)

        report = {
            "summary": {
                "total": total_tests,
                "passed": passed,
                "failed": failed,
                "errors": errors,
                "skipped": skipped,
                "success_rate": (passed / total_tests * 100) if total_tests > 0 else 0
            },
            "suites": {}
        }

        # Group results by suite
        for suite_name in self.test_suites:
            suite_results = [r for r in self.results
                           if any(suite_name in tag for tag in r.test_case.tags)]

            if suite_results:
                report["suites"][suite_name] = {
                    "total": len(suite_results),
                    "passed": sum(1 for r in suite_results if r.status == TestStatus.PASSED),
                    "failed": sum(1 for r in suite_results if r.status == TestStatus.FAILED),
                    "tests": [
                        {
                            "name": r.test_case.name,
                            "status": r.status.value,
                            "duration": r.duration,
                            "validation_message": r.validation_message,
                            "error_message": r.error_message
                        }
                        for r in suite_results
                    ]
                }

        # Failed tests details
        report["failed_tests"] = [
            {
                "name": r.test_case.name,
                "expected_function": r.test_case.expected_function,
                "captured_tools": r.parsed_tools,
                "validation_message": r.validation_message,
                "error_message": r.error_message
            }
            for r in self.results
            if r.status in [TestStatus.FAILED, TestStatus.ERROR]
        ]

        return report

    def print_report(self, report: Dict[str, Any]):
        """Print a formatted test report."""
        print("\n" + "="*60)
        print("TOOL TESTING FRAMEWORK - COMPREHENSIVE REPORT")
        print("="*60)

        summary = report["summary"]
        print(f"\nOVERALL SUMMARY:")
        print(f"  Total Tests: {summary['total']}")
        print(f"  Passed: {summary['passed']} ✓")
        print(f"  Failed: {summary['failed']} ✗")
        print(f"  Errors: {summary['errors']} ⚠")
        print(f"  Success Rate: {summary['success_rate']:.1f}%")

        print("\n" + "-"*60)
        print("TEST SUITE RESULTS:")

        for suite_name, suite_data in report["suites"].items():
            print(f"\n{suite_name.upper()}:")
            print(f"  Total: {suite_data['total']}, Passed: {suite_data['passed']}, "
                  f"Failed: {suite_data['failed']}")

            for test in suite_data["tests"]:
                status_symbol = "✓" if test["status"] == "PASSED" else "✗"
                print(f"    {status_symbol} {test['name']} ({test['duration']:.2f}s)")
                if test["validation_message"]:
                    print(f"      → {test['validation_message']}")

        if report["failed_tests"]:
            print("\n" + "-"*60)
            print("FAILED TEST DETAILS:")
            for failed in report["failed_tests"]:
                print(f"\n  {failed['name']}:")
                print(f"    Expected: {failed['expected_function']}")
                if failed['captured_tools']:
                    print(f"    Captured: {[t.get('function') for t in failed['captured_tools']]}")
                else:
                    print(f"    Captured: None")
                if failed["validation_message"]:
                    print(f"    Issue: {failed['validation_message']}")
                if failed["error_message"]:
                    print(f"    Error: {failed['error_message']}")

        print("\n" + "="*60)

    async def run_quick_test(self):
        """Run a quick subset of tests for rapid iteration."""
        info("test_framework", "Running quick test suite")

        quick_tests = [
            self.test_suites["basic_tools"][0],  # Simple calculation
            self.test_suites["file_operations"][0],  # Read file
            self.test_suites["edge_cases"][0],  # Empty parameters
        ]

        results = []
        for test in quick_tests:
            result = await self.run_test_case(test)
            results.append(result)
            self.results.append(result)

        return self._generate_report()


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Comprehensive Tool Testing Framework')
    parser.add_argument('--suite', help='Run specific test suite',
                       choices=['basic_tools', 'file_operations', 'edge_cases',
                               'complex_scenarios', 'malformed_inputs', 'tool_chaining'])
    parser.add_argument('--quick', action='store_true', help='Run quick test subset')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--output', help='Save report to file')

    args = parser.parse_args()

    # Initialize framework
    framework = ToolTestFramework(debug_mode=args.debug)

    # Run tests
    if args.quick:
        report = await framework.run_quick_test()
    elif args.suite:
        await framework.run_suite(args.suite)
        report = framework._generate_report()
    else:
        report = await framework.run_all_tests()

    # Print report
    framework.print_report(report)

    # Save report if requested
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\nReport saved to: {args.output}")


if __name__ == "__main__":
    asyncio.run(main())