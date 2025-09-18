#!/usr/bin/env python3
"""Test scrolling functionality in the UI."""

import sys
import curses
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.ui.api import UIBuilder


def main(stdscr):
    """Test scrolling with many messages."""

    # Build UI with message list
    ui = UIBuilder(stdscr) \
        .with_header("Scrolling Test - Use Arrow Keys/Page Up/Page Down/Home/End") \
        .with_footer("↑↓: Line scroll | PgUp/PgDn: Page scroll | Home/End: Top/Bottom | ESC: Quit") \
        .with_message_list() \
        .with_input("> ") \
        .build()

    # Add many messages to test scrolling
    for i in range(50):
        sender = "User" if i % 2 == 0 else "Assistant"
        color = "user" if i % 2 == 0 else "assistant"
        ui.add_message(sender, f"Message #{i+1}: This is a test message to demonstrate scrolling functionality. The message list should be scrollable using arrow keys and page up/down keys.", color)

    # Set escape callback to quit
    ui.on_escape = lambda: setattr(ui, 'running', False)

    # Set input callback
    def handle_input(text):
        if text.strip():
            ui.add_message("You", text, "user")
            ui.messages.scroll_to_bottom()
            ui.input.clear()
            ui.draw()

    ui.on_input = handle_input

    # Run the UI
    ui.run()


if __name__ == "__main__":
    curses.wrapper(main)