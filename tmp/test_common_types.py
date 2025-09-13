#!/usr/bin/env python3
"""
Test the common_types and updated response_parser
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.common_types import Response, ToolCall
from libs.response_parser import (
    is_tool_response,
    parse_response,
    extract_tool_calls
)


def test_tool_call_class():
    """Test the ToolCall class"""
    print("\n=== Testing ToolCall Class ===")

    # Create a ToolCall
    tc = ToolCall(
        function='calculate',
        parameters={'expression': '2+2', 'precision': 2},
        raw='<tool_call>{"function": "calculate", "parameters": {"expression": "2+2", "precision": 2}}</tool_call>'
    )

    print(f"ToolCall: {tc}")
    print(f"  Function: {tc.function}")
    print(f"  Parameters: {tc.parameters}")
    print(f"  Dict form: {tc.to_dict()}")

    # Create from dict
    tc2 = ToolCall.from_dict({'function': 'test', 'parameters': {'x': 1}})
    print(f"From dict: {tc2}")


def test_response_class():
    """Test the Response class"""
    print("\n=== Testing Response Class ===")

    # Create a Response with text only
    r1 = Response(text="This is just text")
    print(f"\nText-only response:")
    print(f"  {r1}")
    print(f"  has_tool_calls: {r1.has_tool_calls}")
    print(f"  is_text_only: {r1.is_text_only}")

    # Create a Response with tool calls
    tc1 = ToolCall('calculate', {'expression': '5*5'})
    tc2 = ToolCall('write_file', {'path': 'test.txt', 'content': 'hello'})

    r2 = Response(
        text="Let me calculate and save the result.",
        tool_calls=[tc1, tc2],
        raw_response="Let me calculate and save the result. <tool_call>...</tool_call>"
    )

    print(f"\nResponse with tools:")
    print(f"  {r2}")
    print(f"  has_tool_calls: {r2.has_tool_calls}")
    print(f"  Tool names: {r2.get_tool_names()}")
    print(f"  Get 'calculate': {r2.get_tool_by_name('calculate')}")

    # Tool-only response
    r3 = Response(text="", tool_calls=[tc1])
    print(f"\nTool-only response:")
    print(f"  {r3}")
    print(f"  is_tool_only: {r3.is_tool_only}")

    # Convert to/from dict
    r2_dict = r2.to_dict()
    print(f"\nTo dict: {list(r2_dict.keys())}")
    r2_restored = Response.from_dict(r2_dict)
    print(f"Restored: {r2_restored}")


def test_response_parser_integration():
    """Test response parser with new types"""
    print("\n=== Testing Response Parser Integration ===")

    # Test 1: Parse response with tools
    response_text = """Let me help you with that calculation.
    <tool_call>{"function": "calculate", "parameters": {"expression": "sqrt(16)", "precision": 2}}</tool_call>
    The result is 4."""

    parsed = parse_response(response_text, 'qwen')

    print("\nParsed Response:")
    print(f"  Type: {type(parsed).__name__}")
    print(f"  Text: '{parsed.text}'")
    print(f"  Has tools: {parsed.has_tool_calls}")

    if parsed.has_tool_calls:
        for tc in parsed.tool_calls:
            print(f"  Tool: {tc}")
            print(f"    - Function: {tc.function}")
            print(f"    - Parameters: {tc.parameters}")

    # Test 2: Extract tool calls returns ToolCall objects
    tools = extract_tool_calls(response_text, 'qwen')
    print(f"\nExtracted tools: {len(tools)} ToolCall objects")
    for tool in tools:
        print(f"  - {tool}")

    # Test 3: Multiple tool calls
    multi_response = """
    <tool_call>{"function": "read_file", "parameters": {"path": "data.txt"}}</tool_call>
    Processing...
    <tool_call>{"function": "analyze", "parameters": {"data": "content"}}</tool_call>
    """

    parsed_multi = parse_response(multi_response, 'qwen')
    print(f"\nMultiple tools response:")
    print(f"  Text: '{parsed_multi.text}'")
    print(f"  Tool functions: {parsed_multi.get_tool_names()}")

    # Test 4: Response methods
    calc_tool = parsed_multi.get_tool_by_name('read_file')
    print(f"  Get 'read_file': {calc_tool}")


def test_streaming_scenario():
    """Test with partial/streaming responses"""
    print("\n=== Testing Streaming Scenario ===")

    chunks = [
        "Let me calculate that.",
        "Let me calculate that. <tool_call>",
        "Let me calculate that. <tool_call>{\"function\":",
        "Let me calculate that. <tool_call>{\"function\": \"calc\",",
        "Let me calculate that. <tool_call>{\"function\": \"calc\", \"parameters\": {}}",
        "Let me calculate that. <tool_call>{\"function\": \"calc\", \"parameters\": {}}</tool_call>",
    ]

    for i, chunk in enumerate(chunks):
        is_tool = is_tool_response(chunk, 'qwen')
        parsed = parse_response(chunk, 'qwen')
        print(f"Chunk {i}: has_tool={is_tool}, parsed_tools={len(parsed.tool_calls)}")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Common Types and Updated Response Parser")
    print("=" * 60)

    test_tool_call_class()
    test_response_class()
    test_response_parser_integration()
    test_streaming_scenario()

    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()