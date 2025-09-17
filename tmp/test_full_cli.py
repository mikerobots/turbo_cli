#!/usr/bin/env python3
"""
Test script to verify full_cli basic functionality.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.full_cli import FullCLI


async def test_full_cli():
    """Test the full CLI application initialization."""
    print("Testing Full CLI initialization...")

    try:
        # Create the app
        app = FullCLI()
        print("✅ Full CLI initialized successfully")

        # Check components
        assert app.conversation_manager is not None, "ConversationManager not initialized"
        print("✅ ConversationManager ready")

        assert app.tools_manager is not None, "ToolsManager not initialized"
        print(f"✅ ToolsManager ready with {len(app.available_tools)} tools")

        assert app.ui is not None, "UIController not initialized"
        print("✅ UIController ready")

        assert app.system_prompt is not None, "System prompt not compiled"
        print(f"✅ System prompt compiled ({len(app.system_prompt)} chars)")

        # Test context calculation
        usage = app._calculate_context_usage()
        print(f"✅ Context usage calculation works: {usage:.2f}%")

        # Test command handling without UI
        print("\nTesting command handlers...")

        # Test help command
        await app.cmd_help([])
        print("✅ Help command works")

        # Test context command
        await app.cmd_context([])
        print("✅ Context command works")

        # Test todos command
        await app.cmd_todos([])
        print("✅ TODOs command works")

        print("\n✨ All tests passed!")
        return True

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_full_cli())
    sys.exit(0 if success else 1)