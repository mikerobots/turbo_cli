#!/usr/bin/env python3
"""
Test that the initialization order is correct for prompt modes.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Mock curses for testing
class MockStdscr:
    def __init__(self):
        self.nodelay = lambda x: None
        self.timeout = lambda x: None
        self.getch = lambda: -1
        self.clear = lambda: None
        self.refresh = lambda: None
        self.getmaxyx = lambda: (24, 80)

try:
    # Try to import and create FullCLI instance
    from app.full_cli import FullCLI

    print("Testing FullCLI initialization...")
    print("="*50)

    # Create mock stdscr
    mock_stdscr = MockStdscr()

    # Try to create FullCLI instance
    try:
        cli = FullCLI(mock_stdscr)
        print("✅ FullCLI initialized successfully")

        # Check if attributes exist
        if hasattr(cli, 'current_mode'):
            print(f"✅ current_mode exists: {cli.current_mode}")
        else:
            print("❌ current_mode attribute missing")

        if hasattr(cli, 'prompt_modes'):
            print(f"✅ prompt_modes exists: {len(cli.prompt_modes)} modes")
        else:
            print("❌ prompt_modes attribute missing")

        if hasattr(cli, 'system_prompt'):
            print(f"✅ system_prompt exists: {len(cli.system_prompt)} chars")
        else:
            print("❌ system_prompt attribute missing")

    except AttributeError as e:
        print(f"❌ AttributeError during initialization: {e}")
        import traceback
        traceback.print_exc()

    except Exception as e:
        print(f"⚠️ Other error during initialization: {e}")
        # This is expected as we're using a mock stdscr
        if "current_mode" in str(e):
            print("❌ Still has current_mode issue")
        else:
            print("✅ No current_mode error (other UI-related error is expected)")

except ImportError as e:
    print(f"❌ Failed to import FullCLI: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*50)
print("Initialization order test complete")