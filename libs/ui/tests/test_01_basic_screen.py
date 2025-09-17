#!/usr/bin/env python3
"""
Test 01: Basic Screen
The simplest possible curses test - initialize, display text, exit.
"""

import curses
import sys
import time


def test_basic_screen(stdscr):
    """Test basic screen initialization and text display."""
    # Clear screen
    stdscr.clear()

    # Get screen dimensions
    height, width = stdscr.getmaxyx()

    # Display basic info
    stdscr.addstr(0, 0, "Test 01: Basic Screen")
    stdscr.addstr(1, 0, "=" * 30)
    stdscr.addstr(3, 0, f"Screen size: {width}x{height}")
    stdscr.addstr(5, 0, "Press any key to exit...")

    # Refresh to show changes
    stdscr.refresh()

    # Wait for key press
    stdscr.getch()

    return True


def main():
    """Run the test."""
    print("Test 01: Basic Screen")
    print("-" * 30)
    print("This test will:")
    print("1. Initialize curses")
    print("2. Display screen dimensions")
    print("3. Wait for a key press")
    print("4. Exit cleanly")
    print("\nPress Enter to start...")
    input()

    try:
        result = curses.wrapper(test_basic_screen)
        if result:
            print("✅ Test passed!")
            return 0
        else:
            print("❌ Test failed!")
            return 1
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())