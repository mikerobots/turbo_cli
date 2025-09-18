#!/usr/bin/env python3
"""
Test script for failed tool call logging.
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.logging_manager import create_logger, error, info, LogLevel
from app.tool_execution_manager import ToolExecutionManager
from libs.tools import ToolsManager
from libs.messaging import ConversationManager
from libs.session import SessionManager
from app.cli_config import AppConfig


async def test_failed_tool_logging():
    """Test that failed tool calls are properly logged."""

    # Create logger for failed tool calls
    create_logger("failed_tool_calls", level=LogLevel.DEBUG)
    create_logger("tool_execution", level=LogLevel.DEBUG)

    info("tool_execution", "Starting failed tool logging test")

    # Initialize components
    config = AppConfig()
    tools_manager = ToolsManager("/home/mike/cli")
    conversation = ConversationManager()
    session = SessionManager()

    # Create a mock UI controller
    class MockUI:
        def add_message(self, *args, **kwargs):
            pass
        def draw(self):
            pass
        @property
        def messages(self):
            class Messages:
                def scroll_to_bottom(self):
                    pass
            return Messages()

    ui = MockUI()

    # Create tool execution manager
    tool_exec = ToolExecutionManager(
        tools_manager=tools_manager,
        conversation_manager=conversation,
        session_manager=session,
        ui_controller=ui,
        config=config
    )

    # Test 1: Malformed tool call
    print("\n=== Test 1: Malformed tool call ===")
    malformed_response = """Here's the file contents:

<tool_call>
{"function": "read_file", "parameters": {"file_path": "/test/file.txt"
</tool_call>

The file shows the configuration."""

    should_continue, had_tool_calls = await tool_exec.process_response(malformed_response)
    print(f"Result: should_continue={should_continue}, had_tool_calls={had_tool_calls}")

    # Test 2: Tool execution error (file not found)
    print("\n=== Test 2: Tool execution error ===")
    error_response = """I'll read that file for you.

<tool_call>
{"function": "read_file", "parameters": {"file_path": "/nonexistent/file.txt"}}
</tool_call>"""

    should_continue, had_tool_calls = await tool_exec.process_response(error_response)
    print(f"Result: should_continue={should_continue}, had_tool_calls={had_tool_calls}")

    # Test 3: Invalid tool name
    print("\n=== Test 3: Invalid tool name ===")
    invalid_tool_response = """I'll use a special tool for this.

<tool_call>
{"function": "nonexistent_tool", "parameters": {"param": "value"}}
</tool_call>"""

    should_continue, had_tool_calls = await tool_exec.process_response(invalid_tool_response)
    print(f"Result: should_continue={should_continue}, had_tool_calls={had_tool_calls}")

    # Test 4: Missing required parameters
    print("\n=== Test 4: Missing required parameters ===")
    missing_param_response = """Let me write to that file.

<tool_call>
{"function": "write_file", "parameters": {"content": "test content"}}
</tool_call>"""

    should_continue, had_tool_calls = await tool_exec.process_response(missing_param_response)
    print(f"Result: should_continue={should_continue}, had_tool_calls={had_tool_calls}")

    print("\n=== Test Complete ===")
    print("Check logs/failed_tool_calls.log for the logged LLM responses")
    print("Check logs/tool_execution.log for detailed error messages")


if __name__ == "__main__":
    asyncio.run(test_failed_tool_logging())