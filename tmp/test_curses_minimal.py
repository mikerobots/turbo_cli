#!/usr/bin/env python3
"""Minimal test to check if curses works."""

import curses
import sys
import os

def test(stdscr):
    """Minimal curses test."""
    try:
        # Clear screen
        stdscr.clear()

        # Write a message
        stdscr.addstr(0, 0, "Curses is working!")
        stdscr.addstr(1, 0, "Press any key to exit...")

        # Refresh to show the message
        stdscr.refresh()

        # Wait for a key
        stdscr.getch()

        return 0
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    # Check if we're in a terminal
    if not sys.stdout.isatty():
        print("Error: Not running in a terminal")
        sys.exit(1)

    # Check TERM environment variable
    term = os.environ.get('TERM', '')
    print(f"TERM environment variable: {term}")

    if not term or term == 'dumb':
        print("Error: TERM is not set or is 'dumb'. Curses won't work.")
        print("Try setting: export TERM=xterm-256color")
        sys.exit(1)

    try:
        result = curses.wrapper(test)
        print(f"Test completed: {result}")
    except Exception as e:
        print(f"Curses failed: {e}")
        print("\nThis might be because:")
        print("1. You're not in a real terminal")
        print("2. TERM environment variable is not set correctly")
        print("3. The terminal doesn't support curses operations")