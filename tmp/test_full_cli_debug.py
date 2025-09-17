#!/usr/bin/env python3
"""Debug script to test full_cli initialization."""

import sys
import curses
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

def test_ui(stdscr):
    """Test UI initialization."""
    try:
        from app.full_cli import FullCLI
        print("Creating FullCLI instance...")
        app = FullCLI(stdscr)
        print("FullCLI created successfully")

        # Test if UI is properly initialized
        if hasattr(app, 'ui'):
            print("UI attribute exists")
            if hasattr(app.ui, 'handle_key'):
                print("handle_key method exists")
                # Test handle_key return value
                result = app.ui.handle_key(-1)
                print(f"handle_key(-1) returned: {result} (type: {type(result)})")

        return "Success"
    except Exception as e:
        with open("/tmp/full_cli_debug.log", "w") as f:
            f.write(f"Error during initialization: {e}\n")
            f.write(traceback.format_exc())
        raise

if __name__ == "__main__":
    try:
        result = curses.wrapper(test_ui)
        print(f"Test result: {result}")
    except Exception as e:
        print(f"Failed: {e}")
        if Path("/tmp/full_cli_debug.log").exists():
            print("\nDebug log:")
            print(Path("/tmp/full_cli_debug.log").read_text())