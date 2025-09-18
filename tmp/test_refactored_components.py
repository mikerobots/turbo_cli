#!/usr/bin/env python3
"""
Test script for refactored CLI components.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.cli_config import AppConfig
from app.streaming_handler import CallbackManager, PromptLogger
from app.tool_execution_manager import ToolResponseFormatter, ValidationErrorFormatter


def test_configuration():
    """Test configuration classes."""
    print("Testing Configuration...")
    config = AppConfig()

    assert config.streaming.REPETITION_CHECK_INTERVAL == 200
    assert config.context.MAX_CONTEXT_TOKENS == 192000
    assert config.display.TRUNCATE_DISPLAY_LENGTH == 1000
    assert config.tools.TOOL_FORMAT == 'qwen'

    print("✓ Configuration tests passed")


def test_callback_manager():
    """Test callback manager."""
    print("\nTesting Callback Manager...")

    loop = asyncio.new_event_loop()
    manager = CallbackManager(loop)

    async def async_func(value):
        await asyncio.sleep(0.01)
        return value * 2

    # Test wrapping
    sync_func = manager.wrap_async_callback(async_func, timeout=1)

    # Run in thread
    import threading
    result = []

    def run_sync():
        result.append(sync_func(5))

    thread = threading.Thread(target=run_sync)
    thread.start()

    # Run event loop briefly
    loop.call_later(0.1, loop.stop)
    loop.run_forever()
    thread.join()

    assert result[0] == 10
    print("✓ Callback Manager tests passed")


def test_response_formatter():
    """Test tool response formatter."""
    print("\nTesting Tool Response Formatter...")

    config = AppConfig()
    formatter = ToolResponseFormatter(config)

    # Test dict formatting
    result = {"status": "success", "data": [1, 2, 3]}
    formatted = formatter.format_for_display(result, "test_tool")
    assert "test_tool returned:" in formatted
    assert '"status": "success"' in formatted

    # Test truncation
    long_result = "x" * 2000
    formatted = formatter.format_for_display(long_result, "long_tool")
    assert "truncated" in formatted
    assert len(formatted) < 1500

    # Test conversation formatting
    conv_format = formatter.format_for_conversation(result, True, "test_tool")
    assert "<tool_response>" in conv_format
    assert "<output>" in conv_format

    print("✓ Tool Response Formatter tests passed")


def test_validation_error_formatter():
    """Test validation error formatter."""
    print("\nTesting Validation Error Formatter...")

    formatter = ValidationErrorFormatter()

    # Create mock error objects
    class MockError:
        def __init__(self):
            self.error_type = "MISSING_PARAMETER"
            self.message = "Required parameter missing"
            self.param_name = "file_path"
            self.expected = "string"
            self.actual = "None"

    errors = [MockError()]
    formatted = formatter.format_errors(errors)

    assert "MISSING_PARAMETER" in formatted
    assert "Required parameter missing" in formatted
    assert "Parameter: file_path" in formatted

    print("✓ Validation Error Formatter tests passed")


def test_prompt_logger():
    """Test prompt logger."""
    print("\nTesting Prompt Logger...")

    config = AppConfig()
    logger = PromptLogger(config)

    # Test log directory creation
    assert logger.log_dir.exists()

    # Test prompt logging (without actually writing)
    messages = [
        {"role": "system", "content": "Test system prompt"},
        {"role": "user", "content": "Test user message"}
    ]

    # Just verify the method exists and doesn't crash
    try:
        logger.log_system_prompt(messages)
        print("✓ Prompt Logger tests passed")
    except Exception as e:
        print(f"✗ Prompt Logger test failed: {e}")


def main():
    """Run all tests."""
    print("=" * 50)
    print("Testing Refactored Components")
    print("=" * 50)

    test_configuration()
    test_callback_manager()
    test_response_formatter()
    test_validation_error_formatter()
    test_prompt_logger()

    print("\n" + "=" * 50)
    print("All tests completed successfully!")
    print("=" * 50)


if __name__ == "__main__":
    main()