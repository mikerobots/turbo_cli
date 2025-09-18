#!/usr/bin/env python3
"""
Test script to verify text wrapping in MultilineInputField.
"""

import curses
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.ui.base.components import MultilineInputField
from libs.ui.base.colors import init_colors

def test_wrapping(stdscr):
    """Test the multiline input field with text wrapping."""
    # Initialize colors
    init_colors()

    # Clear screen
    stdscr.clear()
    height, width = stdscr.getmaxyx()

    # Create a window for the input field
    input_height = 5
    input_win = curses.newwin(input_height, width, height - input_height - 1, 0)

    # Create multiline input field
    input_field = MultilineInputField(input_win, "> ", max_lines=input_height)

    # Instructions
    stdscr.addstr(0, 0, "Text Wrapping Test - MultilineInputField")
    stdscr.addstr(1, 0, "=" * (width - 1))
    stdscr.addstr(2, 0, "Type long lines to test wrapping behavior.")
    stdscr.addstr(3, 0, "Use arrow keys to navigate. Ctrl+J to submit. ESC to quit.")
    stdscr.addstr(4, 0, "-" * (width - 1))

    # Display area for submitted text
    display_y = 5
    submitted_text = ""

    def on_submit(text):
        nonlocal submitted_text, display_y
        submitted_text = text
        # Clear display area
        for y in range(5, height - input_height - 2):
            stdscr.move(y, 0)
            stdscr.clrtoeol()
        # Show submitted text
        stdscr.addstr(display_y, 0, "Submitted text:")
        y = display_y + 1
        for line in text.split('\n'):
            if y < height - input_height - 2:
                if len(line) > width - 2:
                    stdscr.addstr(y, 2, line[:width-5] + "...")
                else:
                    stdscr.addstr(y, 2, line)
                y += 1

    input_field.on_submit = on_submit

    # Main loop
    stdscr.refresh()
    input_field.draw()

    while True:
        key = stdscr.getch()

        if key == 27:  # ESC
            break

        # Handle input
        if input_field.handle_key(key):
            input_field.draw()
            stdscr.refresh()

        # Show current line info
        info = f"Line {input_field.cursor_line + 1}/{len(input_field.lines)}, "
        info += f"Col {input_field.cursor_col + 1}, "
        info += f"H-Scroll: {input_field.h_scroll_offset}"
        stdscr.move(height - 1, 0)
        stdscr.clrtoeol()
        stdscr.addstr(height - 1, 0, info[:width-1])
        stdscr.refresh()

if __name__ == "__main__":
    try:
        curses.wrapper(test_wrapping)
        print("Test completed successfully!")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()