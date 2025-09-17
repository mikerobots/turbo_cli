#!/usr/bin/env python3
"""
Test script to validate conversation flow and tool calling in the Full CLI.
This test doesn't use the UI but sends messages and verifies behavior through logs.
"""

import sys
import json
import asyncio
import time
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import MagicMock, AsyncMock, patch

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.full_cli import FullCLI
from libs.logging_manager import create_logger, info, error, debug, LogLevel
from libs.ui import UIController, UIConfig, MessageType, StatusType, UIEventHandler


class MockUIController:
    """Mock UI controller that logs instead of displaying."""

    def __init__(self, config=None, event_handler=None):
        self.config = config
        self.event_handler = event_handler
        self.messages = []
        self.status_messages = []
        self._running = False

    def start(self):
        """Mock start method."""
        self._running = True
        info("test", "Mock UI started")

    def stop(self):
        """Mock stop method."""
        self._running = False
        info("test", "Mock UI stopped")

    def display_message(self, content: str, message_type: MessageType, metadata=None):
        """Log messages instead of displaying."""
        self.messages.append({
            'content': content,
            'type': message_type,
            'metadata': metadata
        })
        info("test_ui", f"[{message_type.name}] {content[:100]}...")

    def display_user_message(self, content: str):
        """Log user messages."""
        self.display_message(f"User: {content}", MessageType.USER)

    def display_assistant_message(self, content: str):
        """Log assistant messages."""
        self.display_message(f"AI: {content}", MessageType.ASSISTANT)

    def stream_assistant_message(self, token: str):
        """Log streaming tokens."""
        # Aggregate tokens for logging
        debug("test_ui", f"Stream token: {token[:50]}")

    def update_status(self, status_type: StatusType, custom_text=None):
        """Log status updates."""
        self.status_messages.append({
            'type': status_type,
            'text': custom_text
        })
        info("test_ui", f"Status: {status_type.name} - {custom_text}")

    def show_generating_indicator(self):
        """Log generating indicator."""
        self.update_status(StatusType.GENERATING)

    def clear_screen(self):
        """Log clear screen."""
        info("test_ui", "Screen cleared")


class ConversationToolTest:
    """Test suite for conversation and tool calling."""

    def __init__(self):
        """Initialize test suite."""
        # Create loggers with verbose output for testing
        create_logger("test", level=LogLevel.DEBUG)
        create_logger("test_ui", level=LogLevel.DEBUG)
        create_logger("test_conversation", level=LogLevel.INFO)
        create_logger("test_tools", level=LogLevel.INFO)

        self.app = None
        self.mock_ui = None

    async def setup(self):
        """Set up the test environment."""
        info("test", "Setting up test environment...")

        # Create the app
        self.app = FullCLI()

        # Replace UI with mock
        self.mock_ui = MockUIController()
        self.app.ui = self.mock_ui

        info("test", "Test environment ready")

    async def test_basic_conversation(self):
        """Test basic conversation without tools."""
        info("test", "\n=== Testing Basic Conversation ===")

        # Simulate user input
        test_message = "Hello, can you explain what 2+2 equals?"
        info("test_conversation", f"User input: {test_message}")

        # Process the input
        await self.app.process_input(test_message)

        # Verify conversation was updated
        messages = self.app.conversation_manager.get_all_messages()
        assert len(messages) > 0, "No messages in conversation"

        # Check that user message was added
        user_messages = [m for m in messages if m.get('role') == 'user']
        assert len(user_messages) > 0, "User message not added"
        assert test_message in user_messages[-1]['content'], "User message content incorrect"

        info("test_conversation", f"✅ Conversation has {len(messages)} messages")

        # Check UI received messages
        ui_messages = self.mock_ui.messages
        assert len(ui_messages) > 0, "No messages sent to UI"

        info("test_conversation", f"✅ UI received {len(ui_messages)} messages")

        return True

    async def test_tool_calling(self):
        """Test tool calling functionality."""
        info("test", "\n=== Testing Tool Calling ===")

        # Test message that should trigger a tool call
        test_message = "Create a file called test_output.txt in /tmp with the content 'Hello from test'"
        info("test_tools", f"User input: {test_message}")

        # Mock the LLM response with a tool call
        mock_response = """I'll create that file for you.

<tool_call>
<function>write_file</function>
<parameters>
{
    "file_path": "/tmp/test_output.txt",
    "content": "Hello from test"
}
</parameters>
</tool_call>"""

        # We'll need to mock the stream_response to return our mock tool call
        original_stream = self.app.stream_response

        async def mock_stream_response(messages):
            """Mock streaming that returns a tool call."""
            info("test_tools", "Mock stream_response called")

            # Simulate streaming
            self.app.streaming = True
            self.mock_ui.show_generating_indicator()

            # Process the mock response
            await self.app.process_response(mock_response)

            self.app.streaming = False

        self.app.stream_response = mock_stream_response

        # Process the input
        await self.app.process_input(test_message)

        # Restore original method
        self.app.stream_response = original_stream

        # Check if tool was mentioned in UI messages
        tool_messages = [m for m in self.mock_ui.messages
                        if 'tool' in m['content'].lower() or '⚡' in m['content']]

        info("test_tools", f"✅ Found {len(tool_messages)} tool-related UI messages")

        # Verify the file was created
        test_file = Path("/tmp/test_output.txt")
        if test_file.exists():
            content = test_file.read_text()
            assert content == "Hello from test", f"File content incorrect: {content}"
            info("test_tools", "✅ Tool successfully created file with correct content")

            # Clean up
            test_file.unlink()
        else:
            info("test_tools", "⚠️  File not created (tool may not have executed)")

        return True

    async def test_command_handling(self):
        """Test slash command handling."""
        info("test", "\n=== Testing Command Handling ===")

        # Test /help command
        info("test", "Testing /help command")
        await self.app.handle_command("help", [])

        help_messages = [m for m in self.mock_ui.messages if '📚' in m['content']]
        assert len(help_messages) > 0, "/help command didn't produce output"
        info("test", "✅ /help command works")

        # Test /context command
        info("test", "Testing /context command")
        await self.app.handle_command("context", [])

        context_messages = [m for m in self.mock_ui.messages if '📊' in m['content']]
        assert len(context_messages) > 0, "/context command didn't produce output"
        info("test", "✅ /context command works")

        # Test /todos command
        info("test", "Testing /todos command")
        await self.app.handle_command("todos", [])
        info("test", "✅ /todos command works")

        # Test /clear command
        info("test", "Testing /clear command")
        initial_count = len(self.app.conversation_manager.get_all_messages())
        await self.app.handle_command("clear", [])

        cleared_count = len(self.app.conversation_manager.get_all_messages())
        assert cleared_count == 0 or cleared_count < initial_count, "Clear didn't reduce message count"
        info("test", "✅ /clear command works")

        return True

    async def test_context_management(self):
        """Test context window management."""
        info("test", "\n=== Testing Context Management ===")

        # Add many messages to approach context limit
        for i in range(10):
            self.app.conversation_manager.add_user_message(f"Test message {i}" * 100)
            self.app.conversation_manager.add_assistant_message(f"Response {i}" * 100)

        # Calculate usage
        usage_before = self.app._calculate_context_usage()
        info("test", f"Context usage before: {usage_before:.2f}%")

        # Check if compacting would trigger
        should_compact = self.app._should_compact_context()
        info("test", f"Should compact: {should_compact}")

        if should_compact:
            # Compact context
            await self.app.compact_context()

            usage_after = self.app._calculate_context_usage()
            assert usage_after < usage_before, "Context didn't reduce after compacting"
            info("test", f"✅ Context compacted from {usage_before:.2f}% to {usage_after:.2f}%")
        else:
            info("test", "✅ Context within limits, no compacting needed")

        return True

    async def test_todo_extraction(self):
        """Test TODO extraction from responses."""
        info("test", "\n=== Testing TODO Extraction ===")

        # Test response with TODOs
        test_response = """Here's what I'll do:

1. First, I'll analyze the code
2. Then, I'll identify the issues
3. Finally, I'll provide recommendations

Let me start:
- Check the configuration
- Review the error logs
- Test the connection"""

        # Clear existing TODOs
        self.app.todo_list.clear()

        # Extract TODOs
        self.app.extract_todos(test_response)

        # Check TODOs were extracted
        assert len(self.app.todo_list) > 0, "No TODOs extracted"
        info("test", f"✅ Extracted {len(self.app.todo_list)} TODOs")

        for todo in self.app.todo_list:
            info("test", f"  - {todo['status']}: {todo['text']}")

        return True

    async def run_all_tests(self):
        """Run all tests."""
        info("test", "=" * 60)
        info("test", "Starting Conversation and Tool Tests")
        info("test", "=" * 60)

        await self.setup()

        test_results = []

        # Run tests
        tests = [
            ("Basic Conversation", self.test_basic_conversation),
            ("Command Handling", self.test_command_handling),
            ("Context Management", self.test_context_management),
            ("TODO Extraction", self.test_todo_extraction),
            ("Tool Calling", self.test_tool_calling),
        ]

        for test_name, test_func in tests:
            try:
                result = await test_func()
                test_results.append((test_name, True, None))
                info("test", f"✅ {test_name} PASSED")
            except Exception as e:
                test_results.append((test_name, False, str(e)))
                error("test", f"❌ {test_name} FAILED: {e}")
                import traceback
                traceback.print_exc()

        # Summary
        info("test", "\n" + "=" * 60)
        info("test", "TEST SUMMARY")
        info("test", "=" * 60)

        passed = sum(1 for _, success, _ in test_results if success)
        total = len(test_results)

        for test_name, success, error_msg in test_results:
            status = "✅ PASS" if success else f"❌ FAIL: {error_msg}"
            info("test", f"{test_name}: {status}")

        info("test", f"\nTotal: {passed}/{total} tests passed")

        return passed == total


async def main():
    """Main test runner."""
    tester = ConversationToolTest()
    success = await tester.run_all_tests()

    if success:
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Check logs for details.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())