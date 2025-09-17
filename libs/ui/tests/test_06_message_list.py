#!/usr/bin/env python3
"""
Test 06: Message List
Test message list component for chat-like display.
"""

import curses
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from libs.ui.base.components import MessageList, InputField, StatusBar, Alignment


def test_message_list(stdscr):
    """Test message list component."""
    # Setup
    stdscr.clear()
    curses.curs_set(1)  # Show cursor for input

    # Initialize colors
    curses.start_color()
    curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)    # User
    curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)   # Assistant
    curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # System

    height, width = stdscr.getmaxyx()

    # Create windows
    message_height = height - 4
    message_win = curses.newwin(message_height, width, 0, 0)
    input_win = curses.newwin(1, width, message_height + 1, 0)
    status_win = curses.newwin(2, width, message_height + 2, 0)

    # Create components
    messages = MessageList(message_win)
    input_field = InputField(input_win, "> ")
    status = StatusBar(status_win)

    # Add some initial messages
    messages.add_message("System", "Welcome to the Message List Test!", 3)
    messages.add_message("System", "Type messages and press Enter to send.", 3)
    messages.add_message("User", "Hello! This is a test message.", 1)
    messages.add_message("Assistant", "Hello! I received your message. This is a response that might be quite long and will need to wrap to multiple lines to display properly.", 2)

    # Set up input callback
    def on_submit(text: str):
        messages.add_message("User", text, 1)
        # Simulate a response
        if "hello" in text.lower():
            messages.add_message("Assistant", "Hello there! How can I help you?", 2)
        elif "test" in text.lower():
            messages.add_message("Assistant", "This is a test response. Everything seems to be working correctly!", 2)
        else:
            messages.add_message("Assistant", f"You said: {text}", 2)

    input_field.on_submit = on_submit

    # Set initial status
    status.set_text("PgUp/PgDn: Scroll | Enter: Send | Ctrl-C: Quit", Alignment.CENTER)

    # Ensure screen is ready and do initial draw
    stdscr.refresh()

    # Initial draw before loop
    messages.draw()
    input_field.draw()
    status.draw()
    stdscr.refresh()

    # Main loop
    while True:
        # Get input
        try:
            key = stdscr.getch()

            # Check if input field handles it
            if not input_field.handle_key(key):
                # Check if message list handles it
                if not messages.handle_key(key):
                    # Handle other keys
                    if key == ord('q') and not input_field.text:
                        break

            # Redraw components after handling input
            messages.draw()
            input_field.draw()
            status.draw()

        except KeyboardInterrupt:
            break

    return True


def main():
    """Run the test."""
    print("Test 06: Message List")
    print("-" * 30)
    print("This test shows a chat-like message interface.")
    print("Type messages and press Enter to send.")
    print("Use PgUp/PgDn to scroll through history.")
    print("Press Ctrl-C to quit.")
    print("\nPress Enter to start...")
    input()

    try:
        result = curses.wrapper(test_message_list)
        if result:
            print("✅ Message list test passed!")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())