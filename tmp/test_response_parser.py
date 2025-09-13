#!/usr/bin/env python3
"""
Test the response parser system
"""

import sys
import os
import json
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.response_parser import (
    is_tool_response,
    parse_response,
    extract_tool_calls,
    ParsedResponse
)


def test_is_tool_response():
    """Test tool response detection"""
    print("\n=== Testing is_tool_response ===")

    test_cases = [
        # Positive cases
        ("<tool_call>test</tool_call>", True, "Complete tool call"),
        ("Text <tool_call>", True, "Partial tool call"),
        ("Multiple <tool_call>1</tool_call> <tool_call>2</tool_call>", True, "Multiple calls"),

        # Negative cases
        ("Just text", False, "Plain text"),
        ("</tool_call>", False, "Only closing tag"),
        ("", False, "Empty string"),
        (None, False, "None input"),
    ]

    for response, expected, desc in test_cases:
        try:
            result = is_tool_response(response, 'qwen')
            status = "✓" if result == expected else "✗"
            print(f"{status} {desc}: {result}")
        except Exception as e:
            print(f"✗ {desc}: Error - {e}")


def test_parse_response():
    """Test response parsing"""
    print("\n=== Testing parse_response ===")

    # Test 1: Simple response with tool call
    response1 = """Let me calculate that for you. <tool_call>{"function": "calculate", "parameters": {"expression": "2+2"}}</tool_call> The answer is 4."""

    parsed1 = parse_response(response1, 'qwen')
    print(f"\nTest 1 - Complete response:")
    print(f"  Text: '{parsed1.text}'")
    print(f"  Tool calls: {parsed1.tool_calls}")
    print(f"  Has tools: {parsed1.has_tool_calls}")

    # Test 2: Multiple tool calls
    response2 = """<tool_call>{"function": "read_file", "parameters": {"path": "test.txt"}}</tool_call>
    Now let me search.
    <tool_call>{"function": "search", "parameters": {"query": "example"}}</tool_call>"""

    parsed2 = parse_response(response2, 'qwen')
    print(f"\nTest 2 - Multiple tool calls:")
    print(f"  Text: '{parsed2.text}'")
    print(f"  Number of tool calls: {len(parsed2.tool_calls)}")
    for i, tool in enumerate(parsed2.tool_calls):
        print(f"  Tool {i+1}: {tool['function']}")

    # Test 3: No tool calls
    response3 = "This is just a regular response without any tool calls."

    parsed3 = parse_response(response3, 'qwen')
    print(f"\nTest 3 - No tool calls:")
    print(f"  Text: '{parsed3.text}'")
    print(f"  Has tools: {parsed3.has_tool_calls}")

    # Test 4: Partial response (streaming scenario)
    response4 = "Let me help. <tool_call>{\"function\": \"calc"

    parsed4 = parse_response(response4, 'qwen')
    print(f"\nTest 4 - Partial response:")
    print(f"  Text: '{parsed4.text}'")
    print(f"  Tool calls found: {len(parsed4.tool_calls)}")


def test_extract_tool_calls():
    """Test tool call extraction"""
    print("\n=== Testing extract_tool_calls ===")

    # Test with valid tool calls
    response = """
    First tool: <tool_call>{"function": "calculate", "parameters": {"expression": "sqrt(16)"}}</tool_call>
    Second tool: <tool_call>{"function": "write_file", "parameters": {"path": "out.txt", "content": "test"}}</tool_call>
    """

    tools = extract_tool_calls(response, 'qwen')
    print(f"\nExtracted {len(tools)} tool calls:")
    for tool in tools:
        print(f"  - {tool['function']}: {list(tool['parameters'].keys())}")

    # Test with malformed JSON (single quotes)
    response2 = "<tool_call>{'function': 'test', 'parameters': {'key': 'value'}}</tool_call>"
    tools2 = extract_tool_calls(response2, 'qwen')
    print(f"\nMalformed JSON handling: {len(tools2)} tools extracted")
    if tools2:
        print(f"  Successfully parsed: {tools2[0]}")


def test_edge_cases():
    """Test edge cases and error handling"""
    print("\n=== Testing Edge Cases ===")

    # Test empty/None inputs
    print("\nEmpty inputs:")
    result = parse_response("", 'qwen')
    print(f"  Empty string: text='{result.text}', tools={result.tool_calls}")

    # Test malformed tool calls
    print("\nMalformed tool calls:")
    malformed = [
        "<tool_call>not json</tool_call>",
        "<tool_call>{broken json}</tool_call>",
        "<tool_call>{'function': 'test'}</tool_call>",  # Missing parameters
    ]

    for response in malformed:
        tools = extract_tool_calls(response, 'qwen')
        print(f"  '{response[:30]}...': {len(tools)} tools")


def test_real_world_scenarios():
    """Test realistic LLM responses"""
    print("\n=== Testing Real-World Scenarios ===")

    # Scenario 1: Math calculation with narrative
    response1 = """I'll help you solve this math problem. Let me calculate the square root of 144.

<tool_call>{"function": "calculate", "parameters": {"expression": "sqrt(144)", "precision": 2}}</tool_call>

Based on the calculation, the square root of 144 is 12."""

    parsed = parse_response(response1, 'qwen')
    print("\nScenario 1 - Math with narrative:")
    print(f"  Text preview: {parsed.text[:100]}...")
    print(f"  Tool function: {parsed.tool_calls[0]['function'] if parsed.tool_calls else 'None'}")

    # Scenario 2: File operations
    response2 = """I'll read the file and then search for the pattern you mentioned.

<tool_call>{"function": "read_file", "parameters": {"path": "/home/user/data.txt"}}</tool_call>

Now searching for occurrences of 'error':

<tool_call>{"function": "search_file_content", "parameters": {"path": "/home/user/data.txt", "pattern": "error.*failed"}}</tool_call>

I found 3 matches in the file."""

    parsed = parse_response(response2, 'qwen')
    print("\nScenario 2 - Multiple file operations:")
    print(f"  Clean text length: {len(parsed.text)} chars")
    print(f"  Tool calls: {[t['function'] for t in parsed.tool_calls]}")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Response Parser System")
    print("=" * 60)

    test_is_tool_response()
    test_parse_response()
    test_extract_tool_calls()
    test_edge_cases()
    test_real_world_scenarios()

    print("\n" + "=" * 60)
    print("✅ All response parser tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()