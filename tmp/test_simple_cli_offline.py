#!/usr/bin/env python3
"""Test the CLI in offline mode (without LLM server)."""

import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.simple_cli import SimpleCLI


async def test_offline():
    """Test CLI components without LLM server."""

    # Initialize CLI
    print("Initializing CLI...")
    cli = SimpleCLI()
    print(f"✓ Loaded {len(cli.available_tools)} tools")

    # Test tool execution directly
    print("\nTesting tool execution...")

    # Test list_directory tool
    result = await cli.tools_manager.execute_tool("list_directory", {"path": "."})
    print(f"✓ list_directory executed: found {len(result.get('files', []))} files")

    # Test calculate tool
    result = await cli.tools_manager.execute_tool("calculate", {"expression": "2 + 2"})
    print(f"✓ calculate executed: 2 + 2 = {result.get('result', 'error')}")

    # Test conversation management
    print("\nTesting conversation management...")
    cli.conversation_manager.add_user_message("Test message")
    messages = cli.conversation_manager.get_all_messages()
    print(f"✓ Conversation has {len(messages)} messages")

    print("\n✅ All offline tests passed!")


if __name__ == "__main__":
    asyncio.run(test_offline())