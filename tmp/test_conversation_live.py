#!/home/mike/cli/venv/bin/python3
"""
Test live conversation with partial CLI.
Requires LLM server running at localhost:8080
"""

import sys
import asyncio
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.partial_full_cli import PartialFullCLI


async def test_conversation():
    """Test a real conversation with the LLM."""
    print("=" * 60)
    print("Testing Live Conversation with Partial CLI")
    print("=" * 60)

    # Check if LLM server is available
    try:
        import requests
        response = requests.get("http://localhost:8080/v1/models", timeout=2)
        print("✅ LLM server is available")
    except Exception as e:
        print("❌ LLM server not available at localhost:8080")
        print("Please start your LLM server and try again:")
        print("  ./server -m model.gguf --port 8080")
        return False

    print("\nStarting conversation test...")
    print("-" * 60)

    app = PartialFullCLI()

    # Test 1: Simple math question
    print("\n📝 Test 1: Simple question")
    await app.process_input("What is 15 + 27? Just give me the number.")

    # Wait for response
    await asyncio.sleep(2)

    # Test 2: Context retention
    print("\n📝 Test 2: Context retention")
    await app.process_input("Remember that my favorite color is blue.")
    await asyncio.sleep(2)

    await app.process_input("What is my favorite color?")
    await asyncio.sleep(2)

    # Test 3: Tool usage
    print("\n📝 Test 3: Tool execution")
    await app.process_input("Create a file /tmp/test_conversation.txt with the content 'Hello from conversation test'")
    await asyncio.sleep(3)

    # Check if file was created
    test_file = Path("/tmp/test_conversation.txt")
    if test_file.exists():
        content = test_file.read_text()
        print(f"\n✅ File created successfully with content: {content}")
        test_file.unlink()  # Clean up
    else:
        print("\n⚠️  File not created (tool may not have been called)")

    # Test 4: Check context stats
    print("\n📝 Test 4: Context statistics")
    await app.process_input("/context")

    # Test 5: TODO extraction
    print("\n📝 Test 5: TODO extraction")
    await app.process_input("Here are the steps to complete: 1. Review the code 2. Fix any bugs 3. Run tests")
    await asyncio.sleep(2)

    await app.process_input("/todos")

    print("\n" + "=" * 60)
    print("Conversation test complete!")
    print("=" * 60)

    return True


async def test_interactive_mode():
    """Run in interactive mode for manual testing."""
    print("\n" + "=" * 60)
    print("Interactive Mode - Test the conversation manually")
    print("Type messages and see responses. Type /exit to quit.")
    print("=" * 60 + "\n")

    app = PartialFullCLI()
    await app.run()


async def main():
    """Main test runner."""
    import argparse

    parser = argparse.ArgumentParser(description='Test Partial CLI conversation')
    parser.add_argument('--interactive', '-i', action='store_true',
                       help='Run in interactive mode')
    parser.add_argument('--auto', '-a', action='store_true',
                       help='Run automated tests')

    args = parser.parse_args()

    if args.interactive:
        await test_interactive_mode()
    elif args.auto:
        success = await test_conversation()
        sys.exit(0 if success else 1)
    else:
        # Default: show options
        print("Partial CLI Conversation Tester")
        print("-" * 30)
        print("Options:")
        print("  --auto        Run automated conversation tests")
        print("  --interactive Run interactive chat mode")
        print()
        print("Example:")
        print("  python3 tmp/test_conversation_live.py --interactive")
        print("  python3 tmp/test_conversation_live.py --auto")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nTest interrupted.")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()