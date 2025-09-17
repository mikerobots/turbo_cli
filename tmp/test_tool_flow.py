#!/usr/bin/env python3
"""
Test script to verify tool call flow in Simple CLI.
Tests that tool results are sent back to LLM and it provides a final response.
"""

import sys
import asyncio
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.simple_cli import SimpleCLI
from libs.logging_manager import create_logger, info, LogLevel


async def test_tool_call_flow():
    """Test that tool calls flow properly back to LLM."""
    print("\n" + "="*50)
    print("TEST: Tool Call Flow")
    print("="*50)

    cli = SimpleCLI()

    # Test message that should trigger a tool call
    test_prompts = [
        "What files are in the /home/mike/cli/tmp directory?",
        "Calculate 123 * 456",
        "Read the first 5 lines of /home/mike/cli/config.json"
    ]

    for prompt in test_prompts:
        print(f"\n--- Testing: {prompt[:50]}...")
        print("User> " + prompt)

        try:
            response = await cli.process_input(prompt)
            print(f"\nFinal response received (first 200 chars):\n{response[:200]}...")

            # Check conversation history to verify flow
            messages = cli.conversation_manager.get_all_messages()
            print(f"\nConversation has {len(messages)} messages")

            # Look for tool call messages
            has_tool_call = False
            has_tool_result = False
            has_final_response = False

            for msg in messages[-5:]:  # Check last 5 messages
                if "tool_calls" in msg:
                    has_tool_call = True
                    print("✓ Found tool call in conversation")
                if msg.get("role") == "user" and "Tool call" in msg.get("content", ""):
                    has_tool_result = True
                    print("✓ Found tool result sent back to LLM")
                if msg.get("role") == "assistant" and msg != messages[-1]:
                    if "tool_calls" not in msg:
                        has_final_response = True

            if messages[-1].get("role") == "assistant":
                has_final_response = True
                print("✓ Found final LLM response after tool execution")

            if has_tool_call and has_tool_result and has_final_response:
                print("✅ Tool call flow completed successfully!")
            else:
                print("⚠️ Tool call flow may be incomplete")

        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()


async def check_logs():
    """Check that prompts are being logged."""
    print("\n" + "="*50)
    print("LOG CHECK")
    print("="*50)

    log_dir = Path(__file__).parent.parent / "logs"

    # Check llm_prompts.log
    llm_prompts_log = log_dir / "llm_prompts.log"
    if llm_prompts_log.exists():
        size = llm_prompts_log.stat().st_size
        if size > 0:
            print(f"✓ llm_prompts.log exists with {size} bytes")
            # Show last few lines
            with open(llm_prompts_log) as f:
                lines = f.readlines()
                if lines:
                    print(f"  Last log entry: {lines[-1][:100]}...")
        else:
            print("⚠️ llm_prompts.log exists but is empty")
    else:
        print("⚠️ llm_prompts.log not found")

    # Check tools.log
    tools_log = log_dir / "tools.log"
    if tools_log.exists() and tools_log.stat().st_size > 0:
        print(f"✓ tools.log exists with {tools_log.stat().st_size} bytes")

    # Check cli.log
    cli_log = log_dir / "cli.log"
    if cli_log.exists() and cli_log.stat().st_size > 0:
        print(f"✓ cli.log exists with {cli_log.stat().st_size} bytes")


async def main():
    """Run tests."""
    print("\n" + "="*50)
    print("TOOL CALL FLOW TEST")
    print("="*50)

    print("\n⚠️ Note: This test requires an LLM server running on localhost:8080")
    print("If tests fail, ensure your LLM server is running.\n")

    try:
        # Test tool call flow
        await test_tool_call_flow()

        # Check logs
        await check_logs()

        print("\n" + "="*50)
        print("TESTS COMPLETED")
        print("="*50)

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())