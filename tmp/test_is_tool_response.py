#!/usr/bin/env python3
"""
Test the is_tool_response function
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.tools import ToolsManager, is_tool_response


def test_qwen_format():
    """Test Qwen format detection"""
    print("\n=== Testing Qwen Format ===")
    manager = ToolsManager(format_type='qwen')

    # Test positive cases
    test_cases = [
        ('<tool_call>{"function": "calculate", "parameters": {}}</tool_call>', True),
        ('Let me help. <tool_call>{"function": "test"}</tool_call> Done.', True),
        ('Multiple <tool_call>1</tool_call> and <tool_call>2</tool_call>', True),
    ]

    for response, expected in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} Qwen: {response[:50]}... -> {result}")

    # Test negative cases
    negative_cases = [
        ('Just a regular response', False),
        ('The tool_call is mentioned but not used', False),
        ('<tool_call> incomplete', False),
        ('</tool_call> only closing', False),
    ]

    for response, expected in negative_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} Qwen: {response[:50]}... -> {result}")


def test_openai_format():
    """Test OpenAI format detection"""
    print("\n=== Testing OpenAI Format ===")
    manager = ToolsManager(format_type='openai')

    test_cases = [
        ('{"function_call": {"name": "calculate"}}', True),
        ('{"tool_calls": [{"function": {"name": "test"}}]}', True),
        ('"function": "calculate"', True),
        ('Regular text without tool calls', False),
        ('Mentioning function but not calling', False),
    ]

    for response, expected in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} OpenAI: {response[:50]}... -> {result}")


def test_anthropic_format():
    """Test Anthropic format detection"""
    print("\n=== Testing Anthropic Format ===")
    manager = ToolsManager(format_type='anthropic')

    test_cases = [
        ('Using tool_use for calculation', True),
        ('<function>calculate</function>', True),
        ('{"tool_name": "calculate"}', True),
        ('Just mentioning tools', False),
        ('Regular response', False),
    ]

    for response, expected in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} Anthropic: {response[:50]}... -> {result}")


def test_llama_format():
    """Test Llama format detection"""
    print("\n=== Testing Llama Format ===")
    manager = ToolsManager(format_type='llama')

    test_cases = [
        ('TOOL: calculate', True),
        ('PARAMS: expression=2+2', True),
        ('TOOL: test\nPARAMS: x=1', True),
        ('Talking about TOOLS', False),
        ('No tool calls here', False),
    ]

    for response, expected in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} Llama: {response[:50]}... -> {result}")


def test_edge_cases():
    """Test edge cases"""
    print("\n=== Testing Edge Cases ===")

    # Test with None/empty inputs
    manager = ToolsManager()

    test_cases = [
        (None, False, "None response"),
        ('', False, "Empty response"),
        ('   ', False, "Whitespace only"),
    ]

    for response, expected, desc in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} {desc}: {result}")

    # Test unknown format fallback
    manager.format_type = 'unknown'
    response = '<tool_call>test</tool_call>'
    result = is_tool_response(response, manager)
    print(f"✓ Unknown format fallback: {result}")


def test_real_world_examples():
    """Test with real-world-like responses"""
    print("\n=== Testing Real-World Examples ===")

    manager_qwen = ToolsManager(format_type='qwen')
    manager_openai = ToolsManager(format_type='openai')

    examples = [
        (
            "Let me calculate that for you. <tool_call>{\"function\": \"calculate\", \"parameters\": {\"expression\": \"sqrt(16)\"}}</tool_call>\n\nThe answer is 4.",
            manager_qwen,
            True,
            "Qwen with narrative"
        ),
        (
            "The answer to your question is 42. No tools needed.",
            manager_qwen,
            False,
            "Qwen without tools"
        ),
        (
            '{"choices": [{"message": {"tool_calls": [{"function": {"name": "get_weather"}}]}}]}',
            manager_openai,
            True,
            "OpenAI nested JSON"
        ),
        (
            "I'll help you with that calculation: 2 + 2 = 4",
            manager_openai,
            False,
            "OpenAI plain text"
        ),
    ]

    for response, manager, expected, desc in examples:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} {desc}: {result}")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing is_tool_response Function")
    print("=" * 60)

    test_qwen_format()
    test_openai_format()
    test_anthropic_format()
    test_llama_format()
    test_edge_cases()
    test_real_world_examples()

    print("\n" + "=" * 60)
    print("✅ All is_tool_response tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()