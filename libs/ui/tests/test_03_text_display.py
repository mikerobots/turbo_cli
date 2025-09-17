#!/usr/bin/env python3
"""
Test 03: Text Display
Test displaying text with wrapping and scrolling.
"""

import curses
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from libs.ui.base.components import TextDisplay


def test_text_display(stdscr):
    """Test text display component."""
    # Clear and setup
    stdscr.clear()
    curses.curs_set(0)  # Hide cursor

    # Initialize colors
    curses.start_color()
    curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_CYAN, curses.COLOR_BLACK)

    # Create a window for text display
    height, width = stdscr.getmaxyx()
    text_height = height - 4  # Leave room for instructions

    # Create text window
    text_win = curses.newwin(text_height, width, 0, 0)
    text_display = TextDisplay(text_win)

    # Add sample text with different colors
    text_display.add_line("=" * 50, 2)
    text_display.add_line("Text Display Component Test", 1)
    text_display.add_line("=" * 50, 2)
    text_display.add_line("")

    # Add 50 lines to test scrolling
    for i in range(50):
        color = (i % 3) + 1  # Cycle through colors 1, 2, 3
        text_display.add_line(f"Line {i+1:3}: This is a test line of text. It can be quite long and should be truncated if needed.", color)

    text_display.add_line("")
    text_display.add_line("=" * 50, 2)
    text_display.add_line("End of content", 1)
    text_display.add_line("=" * 50, 2)

    # Instructions window
    inst_win = curses.newwin(3, width, text_height + 1, 0)

    # Scroll to top initially
    text_display.scroll_pos = 0
    text_display.auto_scroll = False  # Disable auto-scroll for manual control

    # Ensure screen is ready and do initial draw
    stdscr.refresh()

    # Initial draw before loop
    text_display.draw()
    inst_win.clear()
    inst_win.addstr(0, 0, "-" * width)
    scroll_info = f"Line {text_display.scroll_pos + 1}-{min(text_display.scroll_pos + text_height, len(text_display.lines))} of {len(text_display.lines)}"
    inst_win.addstr(1, 0, f"↑/↓: Scroll | PgUp/PgDn: Page | q: Quit | {scroll_info}")
    inst_win.refresh()
    stdscr.refresh()

    # Main loop
    while True:
        # Get input
        key = stdscr.getch()

        if key == ord('q'):
            break
        else:
            # Let the component handle the key
            text_display.handle_key(key)

        # Redraw after handling input
        text_display.draw()

        # Draw instructions with scroll position
        inst_win.clear()
        inst_win.addstr(0, 0, "-" * width)
        scroll_info = f"Line {text_display.scroll_pos + 1}-{min(text_display.scroll_pos + text_height, len(text_display.lines))} of {len(text_display.lines)}"
        inst_win.addstr(1, 0, f"↑/↓: Scroll | PgUp/PgDn: Page | q: Quit | {scroll_info}")
        inst_win.refresh()

    return True


def main():
    """Run the test."""
    print("Test 03: Text Display")
    print("-" * 30)
    print("This test will show a scrollable text display.")
    print("Use ↑/↓ arrows to scroll, 'q' to quit.")
    print("Press Enter to start...")
    input()

    try:
        result = curses.wrapper(test_text_display)
        if result:
            print("✅ Text display test passed!")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())