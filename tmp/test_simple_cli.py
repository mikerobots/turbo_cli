#!/usr/bin/env python3
"""
Test script for the Simple CLI application.
Tests basic input, tool calls, and prompt logging.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.simple_cli import SimpleCLI
from libs.logging_manager import create_logger, info, LogLevel


async def test_basic_response():
    """Test basic text response."""
    print("\n" + "="*50)
    print("TEST 1: Basic Text Response")
    print("="*50)

    cli = SimpleCLI()

    # Test basic question
    response = await cli.process_input("What is 2 + 2?")
    print(f"Response received: {response[:100]}...")
    print("✓ Basic response test completed")


async def test_tool_call():
    """Test tool call functionality."""
    print("\n" + "="*50)
    print("TEST 2: Tool Call Functionality")
    print("="*50)

    cli = SimpleCLI()

    # Test file reading tool
    response = await cli.process_input("Read the contents of the file /home/mike/cli/config.json")
    print(f"Response received (truncated): {response[:200]}...")
    print("✓ Tool call test completed")


async def test_invalid_tool_call():
    """Test invalid tool call correction."""
    print("\n" + "="*50)
    print("TEST 3: Invalid Tool Call Correction")
    print("="*50)

    cli = SimpleCLI()

    # This should trigger validation and correction
    # We'll simulate by asking for a non-existent tool
    response = await cli.process_input("Use the 'make_coffee' tool to make me coffee")
    print(f"Response received: {response[:200]}...")
    print("✓ Invalid tool call test completed")


async def test_calculation():
    """Test calculation tool."""
    print("\n" + "="*50)
    print("TEST 4: Calculation Tool")
    print("="*50)

    cli = SimpleCLI()

    response = await cli.process_input("Calculate the result of 123 * 456")
    print(f"Response received: {response[:200]}...")
    print("✓ Calculation test completed")


async def test_context_management():
    """Test context window management."""
    print("\n" + "="*50)
    print("TEST 5: Context Window Management")
    print("="*50)

    cli = SimpleCLI()

    # Send multiple messages to test context management
    await cli.process_input("Remember that my favorite color is blue")
    await cli.process_input("Remember that my favorite number is 42")
    response = await cli.process_input("What is my favorite color and number?")

    print(f"Response received: {response[:200]}...")
    print("✓ Context management test completed")


async def check_logs():
    """Check that prompts are being logged."""
    print("\n" + "="*50)
    print("TEST 6: Prompt Logging Verification")
    print("="*50)

    # Check if log files exist
    log_dir = Path(__file__).parent.parent / "logs"

    if log_dir.exists():
        llm_prompts_log = log_dir / "llm_prompts.log"
        cli_log = log_dir / "cli.log"
        tools_log = log_dir / "tools.log"

        logs_found = []
        if llm_prompts_log.exists():
            logs_found.append("llm_prompts.log")
            print(f"✓ Found {llm_prompts_log}")

        if cli_log.exists():
            logs_found.append("cli.log")
            print(f"✓ Found {cli_log}")

        if tools_log.exists():
            logs_found.append("tools.log")
            print(f"✓ Found {tools_log}")

        if logs_found:
            print(f"✓ Logging verification completed - {len(logs_found)} log files found")
        else:
            print("⚠ No log files found yet (they will be created on first run)")
    else:
        print("⚠ Logs directory not found (will be created on first run)")


async def main():
    """Run all tests."""
    print("\n" + "="*50)
    print("SIMPLE CLI TEST SUITE")
    print("="*50)

    try:
        # Note: These tests require an LLM server to be running
        print("\n⚠ Note: These tests require an LLM server running on localhost:8080")
        print("If tests fail, ensure your LLM server is running.\n")

        # Run tests
        await test_basic_response()
        await test_tool_call()
        await test_invalid_tool_call()
        await test_calculation()
        await test_context_management()
        await check_logs()

        print("\n" + "="*50)
        print("ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*50)

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        print("\nMake sure:")
        print("1. Your LLM server is running (e.g., ./server -m model.gguf --port 8080)")
        print("2. The config.json file is properly configured")
        print("3. All required libraries are installed")


if __name__ == "__main__":
    asyncio.run(main())