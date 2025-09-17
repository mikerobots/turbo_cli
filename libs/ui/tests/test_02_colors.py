#!/usr/bin/env python3
"""
Test 02: Colors
Test color initialization and display.
"""

import curses
import sys


def test_colors(stdscr):
    """Test color support."""
    # Clear screen
    stdscr.clear()

    # Check color support
    has_colors = curses.has_colors()
    can_change = curses.can_change_color()

    stdscr.addstr(0, 0, "Test 02: Colors")
    stdscr.addstr(1, 0, "=" * 30)
    stdscr.addstr(3, 0, f"Has colors: {has_colors}")
    stdscr.addstr(4, 0, f"Can change colors: {can_change}")
    stdscr.addstr(5, 0, f"Color pairs available: {curses.COLOR_PAIRS}")
    stdscr.addstr(6, 0, f"Colors available: {curses.COLORS}")

    if has_colors:
        # Initialize colors
        curses.start_color()

        # Define color pairs
        curses.init_pair(1, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(4, curses.COLOR_BLUE, curses.COLOR_BLACK)
        curses.init_pair(5, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
        curses.init_pair(6, curses.COLOR_CYAN, curses.COLOR_BLACK)
        curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_BLACK)

        # Display colored text
        y = 8
        stdscr.addstr(y, 0, "Color samples:")
        y += 1

        colors = [
            (1, "Red text"),
            (2, "Green text"),
            (3, "Yellow text"),
            (4, "Blue text"),
            (5, "Magenta text"),
            (6, "Cyan text"),
            (7, "White text"),
        ]

        for color_pair, text in colors:
            stdscr.attron(curses.color_pair(color_pair))
            stdscr.addstr(y, 2, text)
            stdscr.attroff(curses.color_pair(color_pair))
            y += 1

        # Test bold
        stdscr.attron(curses.A_BOLD)
        stdscr.addstr(y + 1, 0, "Bold text")
        stdscr.attroff(curses.A_BOLD)

    stdscr.addstr(stdscr.getmaxyx()[0] - 2, 0, "Press any key to exit...")
    stdscr.refresh()
    stdscr.getch()

    return has_colors


def main():
    """Run the test."""
    print("Test 02: Colors")
    print("-" * 30)
    print("This test will check color support.")
    print("Press Enter to start...")
    input()

    try:
        result = curses.wrapper(test_colors)
        if result:
            print("✅ Colors are supported!")
        else:
            print("⚠️  No color support detected")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())