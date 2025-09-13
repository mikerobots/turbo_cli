#!/usr/bin/env python3
"""
Test the simplified is_tool_response function
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.tools import ToolsManager, is_tool_response


def test_basic_detection():
    """Test basic tool call detection"""
    print("\n=== Testing Basic Detection ===")

    # Create manager (format doesn't matter for simplified version)
    manager = ToolsManager()

    test_cases = [
        # Complete tool calls
        ('<tool_call>{"function": "calculate"}</tool_call>', True, "Complete tool call"),
        ('Text before <tool_call>test</tool_call> text after', True, "Tool call with surrounding text"),

        # Partial responses (important for streaming)
        ('<tool_call>', True, "Opening tag only (partial)"),
        ('<tool_call>{"function": "calc', True, "Partial JSON"),
        ('Let me help. <tool_call>{"func', True, "Partial with narrative"),

        # No tool calls
        ('Just regular text', False, "Plain text"),
        ('Mentioning tool_call without tags', False, "Mention without tags"),
        ('</tool_call> only closing', False, "Only closing tag"),
        ('<tool-call>wrong tag</tool-call>', False, "Wrong tag format"),
    ]

    for response, expected, description in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} {description}: {result}")


def test_edge_cases():
    """Test edge cases"""
    print("\n=== Testing Edge Cases ===")

    manager = ToolsManager()

    # None/empty inputs
    test_cases = [
        (None, False, "None response"),
        ('', False, "Empty string"),
        ('   ', False, "Whitespace only"),
        ('\n\n', False, "Newlines only"),
    ]

    for response, expected, description in test_cases:
        result = is_tool_response(response, manager)
        status = "✓" if result == expected else "✗"
        print(f"{status} {description}: {result}")


def test_format_agnostic():
    """Test that it works regardless of manager format"""
    print("\n=== Testing Format Agnostic ===")

    response = "Let me calculate. <tool_call>test"

    formats = ['qwen', 'openai', 'anthropic', 'llama']

    for format_type in formats:
        manager = ToolsManager(format_type=format_type)
        result = is_tool_response(response, manager)
        print(f"✓ {format_type}: {result} (should all be True)")


def test_streaming_scenarios():
    """Test realistic streaming scenarios"""
    print("\n=== Testing Streaming Scenarios ===")

    manager = ToolsManager()

    # Simulate streaming response chunks
    chunks = [
        "Let me calculate that for you.",
        "Let me calculate that for you. <tool",
        "Let me calculate that for you. <tool_call",
        "Let me calculate that for you. <tool_call>",
        "Let me calculate that for you. <tool_call>{",
        "Let me calculate that for you. <tool_call>{\"function\":",
        "Let me calculate that for you. <tool_call>{\"function\": \"calculate\"",
        "Let me calculate that for you. <tool_call>{\"function\": \"calculate\"}",
        "Let me calculate that for you. <tool_call>{\"function\": \"calculate\"}</tool_call>",
    ]

    for i, chunk in enumerate(chunks):
        result = is_tool_response(chunk, manager)
        expected = i >= 3  # Should be True starting from when <tool_call> appears
        status = "✓" if result == expected else "✗"
        truncated = chunk[:50] + "..." if len(chunk) > 50 else chunk
        print(f"{status} Chunk {i}: {result} - {truncated}")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Simplified is_tool_response Function")
    print("=" * 60)

    test_basic_detection()
    test_edge_cases()
    test_format_agnostic()
    test_streaming_scenarios()

    print("\n" + "=" * 60)
    print("✅ All simplified is_tool_response tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()