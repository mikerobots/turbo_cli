#!/usr/bin/env python3
"""
Simple test to verify terminal UI works.
Run this in an actual terminal (not through pipes).
"""

import sys
import time
import curses
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_curses(stdscr):
    """Test basic curses functionality."""
    # Clear screen
    stdscr.clear()

    # Test writing text
    stdscr.addstr(0, 0, "Testing Terminal UI")
    stdscr.addstr(2, 0, "Line 1: Hello World")
    stdscr.addstr(3, 0, "Line 2: This is a test")
    stdscr.addstr(5, 0, "Press any key to continue...")

    stdscr.refresh()
    stdscr.getch()

    # Test colors
    curses.start_color()
    curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_RED, curses.COLOR_BLACK)

    stdscr.clear()
    stdscr.addstr(0, 0, "Color Test:")
    stdscr.addstr(2, 0, "Green text", curses.color_pair(1))
    stdscr.addstr(3, 0, "Red text", curses.color_pair(2))
    stdscr.addstr(5, 0, "Press any key to exit...")

    stdscr.refresh()
    stdscr.getch()


def main():
    """Main entry point."""
    print("Starting curses test...")
    print("This test requires a real terminal.")
    print("Press Enter to continue or Ctrl+C to cancel...")
    input()

    try:
        curses.wrapper(test_curses)
        print("✅ Curses test successful!")
    except Exception as e:
        print(f"❌ Curses test failed: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())