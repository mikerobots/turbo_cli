#!/usr/bin/env python3
"""
Simple test to verify the tool call flow structure.
"""

import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.simple_cli import SimpleCLI


def test_conversation_structure():
    """Test that conversation structure is correct for tool calls."""
    print("\n" + "="*50)
    print("TEST: Conversation Structure for Tool Calls")
    print("="*50)

    cli = SimpleCLI()

    # Manually simulate what would happen with tool calls
    # Add a user message
    cli.conversation_manager.add_user_message("List files in current directory")

    # Simulate assistant making a tool call
    tool_call_msg = {
        "role": "assistant",
        "content": "I'll list the files in the current directory.",
        "tool_calls": [
            {
                "id": "call_001",
                "function": {
                    "name": "list_directory",
                    "arguments": '{"path": "."}'
                }
            }
        ]
    }
    cli.conversation_manager.messages.append(tool_call_msg)

    # Simulate tool result being sent back
    tool_result_msg = {
        "role": "user",
        "content": 'Tool call call_001 result:\n{\n  "files": ["file1.txt", "file2.py"],\n  "directories": ["subdir1", "subdir2"]\n}'
    }
    cli.conversation_manager.messages.append(tool_result_msg)

    # Simulate final assistant response
    cli.conversation_manager.add_assistant_message(
        "The current directory contains 2 files (file1.txt, file2.py) and 2 subdirectories (subdir1, subdir2)."
    )

    # Verify conversation structure
    messages = cli.conversation_manager.get_all_messages()
    print(f"\nConversation has {len(messages)} messages:")

    for i, msg in enumerate(messages):
        role = msg.get("role")
        has_tool_calls = "tool_calls" in msg
        content_preview = msg.get("content", "")[:50]

        if has_tool_calls:
            print(f"{i+1}. {role}: {content_preview}... [HAS TOOL CALLS]")
        else:
            print(f"{i+1}. {role}: {content_preview}...")

    # Verify the expected flow
    expected_flow = [
        ("user", False),      # User request
        ("assistant", True),  # Assistant with tool call
        ("user", False),      # Tool result sent back
        ("assistant", False)  # Final response
    ]

    actual_flow = [(msg["role"], "tool_calls" in msg) for msg in messages]

    if actual_flow == expected_flow:
        print("\n✅ Conversation structure is correct for tool call flow!")
        print("   1. User makes request")
        print("   2. Assistant calls tool")
        print("   3. Tool result sent back as user message")
        print("   4. Assistant provides final response")
    else:
        print("\n⚠️ Conversation structure doesn't match expected flow")
        print(f"Expected: {expected_flow}")
        print(f"Actual: {actual_flow}")


def test_message_format():
    """Test that messages are properly formatted."""
    print("\n" + "="*50)
    print("TEST: Message Formatting")
    print("="*50)

    cli = SimpleCLI()

    # Test _prepare_messages method
    cli.conversation_manager.add_user_message("Test message")
    messages = cli._prepare_messages()

    print(f"Prepared {len(messages)} messages:")
    for msg in messages:
        print(f"  - Role: {msg['role']}, Content length: {len(msg.get('content', ''))}")

    # Should have system message + user message
    if len(messages) >= 2 and messages[0]["role"] == "system":
        print("✅ System prompt properly included")
    else:
        print("⚠️ System prompt may be missing")


def main():
    """Run tests."""
    print("\n" + "="*50)
    print("SIMPLE TOOL FLOW STRUCTURE TEST")
    print("="*50)

    try:
        test_conversation_structure()
        test_message_format()

        print("\n" + "="*50)
        print("TESTS COMPLETED")
        print("="*50)

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()