#!/usr/bin/env python3
"""
Direct Tool Testing Harness
Tests tool parsing, validation, and execution directly without CLI overhead.
"""

import sys
import json
import asyncio
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import traceback

sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.logging_manager import create_logger, info, error, debug, LogLevel
from libs.response_parser import parse_response, extract_tool_calls, is_tool_response
from libs.response_validator import validate_response, ValidationLevel
from libs.tools import ToolsManager
from libs.system_prompt import compile_prompt
from libs.config_manager import load_config
from libs.llm_stream import stream, send, LLMEndpoint


class TestStatus(Enum):
    """Test result status."""
    PASSED = "✓ PASSED"
    FAILED = "✗ FAILED"
    PARTIAL = "⚠ PARTIAL"
    ERROR = "⚠ ERROR"


@dataclass
class ToolTest:
    """Single tool test case."""
    name: str
    description: str
    # Input
    llm_response: str  # Simulated LLM response
    # Expected outputs
    should_detect_tool: bool = True
    expected_function: Optional[str] = None
    expected_params: Optional[Dict[str, Any]] = None
    expected_text: Optional[str] = None
    # Validation
    should_validate: bool = True
    should_execute: bool = True
    # Tags for categorization
    tags: List[str] = field(default_factory=list)


@dataclass
class TestResult:
    """Result of a test execution."""
    test: ToolTest
    status: TestStatus
    duration: float
    # Actual results
    detected_tool: bool = False
    parsed_response: Optional[Any] = None
    extracted_tools: List[Any] = field(default_factory=list)
    validation_result: Optional[Any] = None
    execution_result: Optional[Any] = None
    # Error tracking
    error_stage: str = ""
    error_message: str = ""
    error_trace: str = ""


class DirectToolTester:
    """Direct testing of tool system components."""

    def __init__(self, verbose: bool = False):
        """Initialize the tester."""
        self.verbose = verbose

        # Initialize logging
        create_logger("tool_test", level=LogLevel.DEBUG if verbose else LogLevel.INFO)
        create_logger("parser_test", level=LogLevel.DEBUG if verbose else LogLevel.INFO)
        create_logger("validator_test", level=LogLevel.DEBUG if verbose else LogLevel.INFO)

        # Initialize tools manager
        project_root = Path(__file__).parent.parent
        self.tools_manager = ToolsManager(
            root_dir=str(project_root),
            format_type='qwen'
        )

        # Load config
        self.config = load_config()

        # Test results
        self.results: List[TestResult] = []

        info("tool_test", f"Initialized tester with {len(self.tools_manager.list_tools())} tools")

    def create_test_suites(self) -> Dict[str, List[ToolTest]]:
        """Create comprehensive test suites."""
        return {
            "basic_parsing": self._create_basic_parsing_tests(),
            "malformed_responses": self._create_malformed_tests(),
            "edge_cases": self._create_edge_case_tests(),
            "complex_tools": self._create_complex_tool_tests(),
            "multiple_tools": self._create_multiple_tool_tests(),
            "mixed_content": self._create_mixed_content_tests(),
        }

    def _create_basic_parsing_tests(self) -> List[ToolTest]:
        """Test basic tool parsing scenarios."""
        return [
            ToolTest(
                name="simple_calculate",
                description="Basic calculation tool call",
                llm_response="""I'll calculate that for you.

<tool_call>
<function=calculate>
<parameter=expression>25 + 17</parameter>
</function>
</tool_call>""",
                expected_function="calculate",
                expected_params={"expression": "25 + 17"},
                expected_text="I'll calculate that for you.",
                tags=["basic", "calculate"]
            ),

            ToolTest(
                name="read_file_basic",
                description="Basic file reading",
                llm_response="""<tool_call>
<function=read_file>
<parameter=file_path>config.json</parameter>
</function>
</tool_call>""",
                expected_function="read_file",
                expected_params={"file_path": "config.json"},
                expected_text="",
                tags=["basic", "file"]
            ),

            ToolTest(
                name="json_format_tool",
                description="Tool call in JSON format",
                llm_response="""Let me save that.
<tool_call>
{"function": "save_memory", "parameters": {"fact": "test data", "scope": "project"}}
</tool_call>""",
                expected_function="save_memory",
                expected_params={"fact": "test data", "scope": "project"},
                expected_text="Let me save that.",
                tags=["basic", "json"]
            ),

            ToolTest(
                name="no_params_tool",
                description="Tool with default parameters",
                llm_response="""<tool_call>
<function=list_directory>
<parameter=path>.</parameter>
</function>
</tool_call>""",
                expected_function="list_directory",
                expected_params={"path": "."},
                tags=["basic", "default_params"]
            ),
        ]

    def _create_malformed_tests(self) -> List[ToolTest]:
        """Test malformed tool responses."""
        return [
            ToolTest(
                name="missing_closing_tag",
                description="Missing </tool_call> tag",
                llm_response="""<tool_call>
<function=calculate>
<parameter=expression>10 + 5</parameter>
</function>""",
                expected_function="calculate",
                expected_params={"expression": "10 + 5"},
                tags=["malformed", "unclosed"]
            ),

            ToolTest(
                name="missing_opening_tag",
                description="Missing <tool_call> tag",
                llm_response="""Let me calculate.
<function=calculate>
<parameter=expression>10 + 5</parameter>
</function>
</tool_call>""",
                expected_function="calculate",
                expected_params={"expression": "10 + 5"},
                tags=["malformed", "no_open"]
            ),

            ToolTest(
                name="unclosed_function",
                description="Unclosed function tag",
                llm_response="""<tool_call>
<function=read_file>
<parameter=file_path>test.txt</parameter>
</tool_call>""",
                expected_function="read_file",
                expected_params={"file_path": "test.txt"},
                tags=["malformed", "unclosed_func"]
            ),

            ToolTest(
                name="single_quotes_json",
                description="JSON with single quotes",
                llm_response="""<tool_call>
{'function': 'calculate', 'parameters': {'expression': '5 * 5'}}
</tool_call>""",
                expected_function="calculate",
                expected_params={"expression": "5 * 5"},
                tags=["malformed", "quotes"]
            ),

            ToolTest(
                name="incomplete_json",
                description="Incomplete JSON in tool call",
                llm_response="""<tool_call>
{"function": "save_memory", "parameters": {"key": "test"</tool_call>""",
                should_detect_tool=True,
                should_validate=False,  # This should fail validation
                tags=["malformed", "incomplete"]
            ),
        ]

    def _create_edge_case_tests(self) -> List[ToolTest]:
        """Test edge cases."""
        return [
            ToolTest(
                name="special_chars_in_params",
                description="Special characters in parameters",
                llm_response="""<tool_call>
<function=calculate>
<parameter=expression>(10 + 5) * 2 / (3 - 1)</parameter>
</function>
</tool_call>""",
                expected_function="calculate",
                expected_params={"expression": "(10 + 5) * 2 / (3 - 1)"},
                tags=["edge", "special_chars"]
            ),

            ToolTest(
                name="multiline_param_value",
                description="Multi-line parameter value",
                llm_response="""<tool_call>
<function=write_file>
<parameter=file_path>test.txt</parameter>
<parameter=content>Line 1
Line 2
Line 3</parameter>
</function>
</tool_call>""",
                expected_function="write_file",
                expected_params={"file_path": "test.txt", "content": "Line 1\nLine 2\nLine 3"},
                tags=["edge", "multiline"]
            ),

            ToolTest(
                name="empty_param_value",
                description="Empty parameter value",
                llm_response="""<tool_call>
<function=write_file>
<parameter=file_path>empty.txt</parameter>
<parameter=content></parameter>
</function>
</tool_call>""",
                expected_function="write_file",
                expected_params={"file_path": "empty.txt", "content": ""},
                tags=["edge", "empty"]
            ),

            ToolTest(
                name="numeric_params",
                description="Numeric parameter values",
                llm_response="""<tool_call>
<function=calculate>
<parameter=expression>3.14159 * 2.71828</parameter>
</function>
</tool_call>""",
                expected_function="calculate",
                expected_params={"expression": "3.14159 * 2.71828"},
                tags=["edge", "numeric"]
            ),
        ]

    def _create_complex_tool_tests(self) -> List[ToolTest]:
        """Test complex tool scenarios."""
        return [
            ToolTest(
                name="nested_json_params",
                description="Complex fact in save_memory",
                llm_response="""<tool_call>
{"function": "save_memory", "parameters": {"fact": "Configuration: nested data structure with value", "scope": "global"}}
</tool_call>""",
                expected_function="save_memory",
                expected_params={"fact": "Configuration: nested data structure with value", "scope": "global"},
                tags=["complex", "nested"]
            ),

            ToolTest(
                name="glob_pattern",
                description="Glob pattern tool call",
                llm_response="""<tool_call>
<function=glob>
<parameter=pattern>**/*.py</parameter>
</function>
</tool_call>""",
                expected_function="glob",
                expected_params={"pattern": "**/*.py"},
                tags=["complex", "glob"]
            ),

            ToolTest(
                name="regex_search",
                description="Regex pattern in search",
                llm_response="""<tool_call>
<function=search_file_content>
<parameter=pattern>def\\s+\\w+\\(.*\\):</parameter>
<parameter=path>.</parameter>
</function>
</tool_call>""",
                expected_function="search_file_content",
                expected_params={"pattern": r"def\s+\w+\(.*\):", "path": "."},
                tags=["complex", "regex"]
            ),
        ]

    def _create_multiple_tool_tests(self) -> List[ToolTest]:
        """Test multiple tool calls."""
        return [
            ToolTest(
                name="sequential_tools",
                description="Two sequential tool calls",
                llm_response="""First, I'll calculate:
<tool_call>
<function=calculate>
<parameter=expression>10 * 5</parameter>
</function>
</tool_call>

Now I'll save it:
<tool_call>
<function=save_memory>
<parameter=fact>The result of 10 * 5 is 50</parameter>
<parameter=scope>project</parameter>
</function>
</tool_call>""",
                should_detect_tool=True,
                expected_function="calculate",  # First tool
                tags=["multiple", "sequential"]
            ),

            ToolTest(
                name="three_tools",
                description="Three tool calls in sequence",
                llm_response="""<tool_call>
<function=read_file>
<parameter=file_path>input.txt</parameter>
</function>
</tool_call>

<tool_call>
<function=calculate>
<parameter=expression>100 / 4</parameter>
</function>
</tool_call>

<tool_call>
<function=write_file>
<parameter=file_path>output.txt</parameter>
<parameter=content>Result: 25</parameter>
</function>
</tool_call>""",
                should_detect_tool=True,
                tags=["multiple", "three"]
            ),
        ]

    def _create_mixed_content_tests(self) -> List[ToolTest]:
        """Test mixed content with tools and text."""
        return [
            ToolTest(
                name="text_before_and_after",
                description="Text before and after tool call",
                llm_response="""Let me help you with that calculation.

<tool_call>
<function=calculate>
<parameter=expression>15 + 25</parameter>
</function>
</tool_call>

The result should be 40.""",
                expected_function="calculate",
                expected_params={"expression": "15 + 25"},
                expected_text=None,  # Don't check text exactly due to whitespace normalization
                tags=["mixed", "text"]
            ),

            ToolTest(
                name="explanation_with_tool",
                description="Detailed explanation with tool",
                llm_response="""To solve this problem, I need to:
1. Read the configuration
2. Parse the values
3. Calculate the result

<tool_call>
<function=read_file>
<parameter=file_path>config.json</parameter>
</function>
</tool_call>

After reading the file, I'll process the data.""",
                expected_function="read_file",
                tags=["mixed", "explanation"]
            ),
        ]

    async def run_test(self, test: ToolTest) -> TestResult:
        """Run a single test."""
        start_time = time.time()
        result = TestResult(
            test=test,
            status=TestStatus.PASSED,
            duration=0
        )

        try:
            # Stage 1: Detection
            result.detected_tool = is_tool_response(test.llm_response, 'qwen')

            if test.should_detect_tool and not result.detected_tool:
                result.status = TestStatus.FAILED
                result.error_stage = "detection"
                result.error_message = "Failed to detect tool in response"
            elif not test.should_detect_tool and result.detected_tool:
                result.status = TestStatus.FAILED
                result.error_stage = "detection"
                result.error_message = "Incorrectly detected tool in response"

            # Stage 2: Parsing
            if result.detected_tool:
                try:
                    result.parsed_response = parse_response(test.llm_response, 'qwen')
                    result.extracted_tools = result.parsed_response.tool_calls

                    # Verify parsing results
                    if test.expected_function:
                        if not result.extracted_tools:
                            result.status = TestStatus.FAILED
                            result.error_stage = "parsing"
                            result.error_message = "No tools extracted from response"
                        else:
                            first_tool = result.extracted_tools[0]
                            if first_tool.function != test.expected_function:
                                result.status = TestStatus.FAILED
                                result.error_stage = "parsing"
                                result.error_message = f"Expected function '{test.expected_function}', got '{first_tool.function}'"

                            if test.expected_params is not None:
                                if first_tool.parameters != test.expected_params:
                                    result.status = TestStatus.PARTIAL
                                    result.error_stage = "parsing"
                                    result.error_message = f"Parameter mismatch. Expected: {test.expected_params}, Got: {first_tool.parameters}"

                    if test.expected_text is not None:
                        actual_text = result.parsed_response.text.strip()
                        expected_text = test.expected_text.strip()
                        if actual_text != expected_text:
                            if result.status == TestStatus.PASSED:
                                result.status = TestStatus.PARTIAL
                            result.error_stage = "parsing"
                            result.error_message = f"Text mismatch. Expected: '{expected_text}', Got: '{actual_text}'"

                except Exception as e:
                    result.status = TestStatus.ERROR
                    result.error_stage = "parsing"
                    result.error_message = str(e)
                    result.error_trace = traceback.format_exc()

            # Stage 3: Validation
            if test.should_validate and result.parsed_response and result.extracted_tools:
                try:
                    result.validation_result = validate_response(
                        result.parsed_response,
                        tools_manager=self.tools_manager,
                        level=ValidationLevel.NORMAL
                    )

                    if not result.validation_result.is_valid:
                        if result.status == TestStatus.PASSED:
                            result.status = TestStatus.PARTIAL
                        result.error_stage = "validation"
                        # Handle ValidationError objects
                        errors = []
                        for e in result.validation_result.errors:
                            if hasattr(e, 'error_type') and hasattr(e, 'message'):
                                errors.append(f"{e.error_type.value}: {e.message}")
                            else:
                                errors.append(str(e))
                        result.error_message = f"Validation failed: {'; '.join(errors)}"

                except Exception as e:
                    result.status = TestStatus.ERROR
                    result.error_stage = "validation"
                    result.error_message = str(e)
                    result.error_trace = traceback.format_exc()

            # Stage 4: Execution (mock)
            if test.should_execute and result.validation_result and result.validation_result.is_valid:
                try:
                    # We'll mock execution to avoid side effects
                    for tool in result.extracted_tools:
                        # Check if tool exists - list_tools returns strings
                        available_tools = self.tools_manager.list_tools()
                        if tool.function not in available_tools:
                            result.status = TestStatus.FAILED
                            result.error_stage = "execution"
                            result.error_message = f"Tool '{tool.function}' not found in {available_tools}"
                            break
                        else:
                            # Mock successful execution
                            result.execution_result = {"status": "mocked", "tool": tool.function}

                except Exception as e:
                    result.status = TestStatus.ERROR
                    result.error_stage = "execution"
                    result.error_message = str(e)
                    result.error_trace = traceback.format_exc()

        except Exception as e:
            result.status = TestStatus.ERROR
            result.error_stage = "unknown"
            result.error_message = str(e)
            result.error_trace = traceback.format_exc()

        result.duration = time.time() - start_time
        return result

    async def run_suite(self, suite_name: str, tests: List[ToolTest]) -> List[TestResult]:
        """Run a test suite."""
        print(f"\n{'='*60}")
        print(f"Running Suite: {suite_name.upper()}")
        print(f"{'='*60}")

        suite_results = []
        for test in tests:
            print(f"\n  Testing: {test.name}")
            print(f"  Description: {test.description}")

            result = await self.run_test(test)
            suite_results.append(result)
            self.results.append(result)

            # Print immediate result
            print(f"  Status: {result.status.value}")
            if result.error_message:
                print(f"  Issue: {result.error_message}")
            if self.verbose and result.error_trace:
                print(f"  Trace:\n{result.error_trace}")

        return suite_results

    async def run_all_tests(self):
        """Run all test suites."""
        suites = self.create_test_suites()

        print("\n" + "="*60)
        print("DIRECT TOOL TESTING HARNESS")
        print("="*60)
        print(f"Testing {sum(len(tests) for tests in suites.values())} cases across {len(suites)} suites")

        for suite_name, tests in suites.items():
            await self.run_suite(suite_name, tests)

        self.print_summary()
        return self.generate_report()

    def print_summary(self):
        """Print test summary."""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == TestStatus.PASSED)
        partial = sum(1 for r in self.results if r.status == TestStatus.PARTIAL)
        failed = sum(1 for r in self.results if r.status == TestStatus.FAILED)
        errors = sum(1 for r in self.results if r.status == TestStatus.ERROR)

        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {total}")
        print(f"  ✓ Passed: {passed} ({passed/total*100:.1f}%)")
        print(f"  ⚠ Partial: {partial} ({partial/total*100:.1f}%)")
        print(f"  ✗ Failed: {failed} ({failed/total*100:.1f}%)")
        print(f"  ⚠ Errors: {errors} ({errors/total*100:.1f}%)")

        if failed + errors > 0:
            print("\nFailed/Error Tests:")
            for r in self.results:
                if r.status in [TestStatus.FAILED, TestStatus.ERROR]:
                    print(f"  - {r.test.name}: {r.error_message}")

    def generate_report(self) -> Dict[str, Any]:
        """Generate detailed report."""
        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "summary": {
                "total": len(self.results),
                "passed": sum(1 for r in self.results if r.status == TestStatus.PASSED),
                "partial": sum(1 for r in self.results if r.status == TestStatus.PARTIAL),
                "failed": sum(1 for r in self.results if r.status == TestStatus.FAILED),
                "errors": sum(1 for r in self.results if r.status == TestStatus.ERROR),
            },
            "by_stage": {
                "detection": sum(1 for r in self.results if r.error_stage == "detection"),
                "parsing": sum(1 for r in self.results if r.error_stage == "parsing"),
                "validation": sum(1 for r in self.results if r.error_stage == "validation"),
                "execution": sum(1 for r in self.results if r.error_stage == "execution"),
            },
            "tests": [
                {
                    "name": r.test.name,
                    "status": r.status.value,
                    "duration": r.duration,
                    "error_stage": r.error_stage,
                    "error_message": r.error_message,
                    "detected_tool": r.detected_tool,
                    "extracted_functions": [t.function for t in r.extracted_tools] if r.extracted_tools else [],
                }
                for r in self.results
            ]
        }
        return report


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Direct Tool Testing Harness')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--suite', help='Run specific test suite')
    parser.add_argument('--output', help='Save report to JSON file')

    args = parser.parse_args()

    tester = DirectToolTester(verbose=args.verbose)

    if args.suite:
        suites = tester.create_test_suites()
        if args.suite in suites:
            await tester.run_suite(args.suite, suites[args.suite])
            tester.print_summary()
        else:
            print(f"Unknown suite: {args.suite}")
            print(f"Available suites: {', '.join(suites.keys())}")
            return
    else:
        report = await tester.run_all_tests()

        if args.output:
            with open(args.output, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"\nReport saved to: {args.output}")


if __name__ == "__main__":
    asyncio.run(main())