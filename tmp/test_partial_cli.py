#!/home/mike/cli/venv/bin/python3
"""
Test script for partial CLI to verify conversation and tool execution.
"""

import sys
import asyncio
import tempfile
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.partial_full_cli import PartialFullCLI


async def test_partial_cli():
    """Test the partial CLI functionality."""
    print("Testing Partial CLI...")
    print("=" * 60)

    app = PartialFullCLI()

    # Test 1: Simple conversation
    print("\nTest 1: Simple conversation")
    await app.process_input("What is 5 + 3?")

    # Test 2: Command handling
    print("\nTest 2: Commands")
    await app.process_input("/context")
    await app.process_input("/todos")

    # Test 3: Tool execution (mock)
    print("\nTest 3: Tool request")
    temp_file = Path(tempfile.gettempdir()) / "test_partial.txt"
    await app.process_input(f"Write 'Test from partial CLI' to file {temp_file}")

    # Test 4: Context accumulation
    print("\nTest 4: Context")
    await app.process_input("My name is TestUser")
    await app.process_input("What is my name?")

    print("\n" + "=" * 60)
    print("Tests complete! Check output above.")

    # Cleanup
    if temp_file.exists():
        temp_file.unlink()
        print(f"Cleaned up: {temp_file}")


if __name__ == "__main__":
    asyncio.run(test_partial_cli())