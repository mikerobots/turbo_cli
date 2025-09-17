#!/usr/bin/env python3
"""
Debug script for scrolling issue.
"""

import curses
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from libs.ui.base.components import TextDisplay


def test_scroll(stdscr):
    """Test scrolling functionality."""
    # Setup
    stdscr.clear()
    curses.curs_set(0)

    height, width = stdscr.getmaxyx()

    # Create window for text (leave 3 lines for debug info)
    text_height = height - 3
    text_win = curses.newwin(text_height, width, 0, 0)

    # Create TextDisplay
    text_display = TextDisplay(text_win)
    text_display.auto_scroll = False  # Manual scrolling

    # Add test lines
    for i in range(100):
        text_display.add_line(f"Line {i+1}: Test content for scrolling")

    # Debug window
    debug_win = curses.newwin(3, width, text_height, 0)

    # Start at top
    text_display.scroll_pos = 0

    while True:
        # Draw text
        text_display.draw()

        # Draw debug info
        debug_win.clear()
        debug_win.addstr(0, 0, "-" * width)
        debug_info = (
            f"Pos: {text_display.scroll_pos} | "
            f"Lines: {len(text_display.lines)} | "
            f"Height: {text_height} | "
            f"Visible: {text_display.scroll_pos+1}-{min(text_display.scroll_pos+text_height, len(text_display.lines))}"
        )
        debug_win.addstr(1, 0, debug_info)
        debug_win.addstr(2, 0, "↑/↓: Line | PgUp/PgDn: Page | Home/End: Jump | q: Quit")
        debug_win.refresh()

        # Get key
        key = stdscr.getch()

        if key == ord('q'):
            break
        elif key == curses.KEY_UP:
            text_display.scroll_up()
        elif key == curses.KEY_DOWN:
            text_display.scroll_down()
        elif key == curses.KEY_PPAGE:
            text_display.scroll_up(10)
        elif key == curses.KEY_NPAGE:
            text_display.scroll_down(10)
        elif key == curses.KEY_HOME:
            text_display.scroll_pos = 0
        elif key == curses.KEY_END:
            text_display.scroll_to_bottom()

    return True


def main():
    """Run the test."""
    print("Scroll Debug Test")
    print("-" * 30)
    print("Testing scrolling functionality")
    print("Press Enter to start...")
    input()

    try:
        result = curses.wrapper(test_scroll)
        if result:
            print("✅ Test completed")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())