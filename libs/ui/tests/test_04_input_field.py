#!/usr/bin/env python3
"""
Test 04: Input Field
Test basic input field with cursor movement and editing.
"""

import curses
import sys


class SimpleInputField:
    """Simple input field component."""

    def __init__(self, window, prompt="> "):
        """Initialize input field."""
        self.window = window
        self.prompt = prompt
        self.text = ""
        self.cursor_pos = 0
        self.history = []

    def draw(self):
        """Draw the input field."""
        self.window.clear()
        height, width = self.window.getmaxyx()

        # Draw prompt and text
        display_text = self.prompt + self.text
        if len(display_text) < width:
            self.window.addstr(0, 0, display_text)
        else:
            # Truncate if too long
            self.window.addstr(0, 0, display_text[:width-1])

        # Position cursor
        cursor_x = len(self.prompt) + self.cursor_pos
        if cursor_x < width:
            self.window.move(0, cursor_x)

        self.window.refresh()

    def handle_key(self, key):
        """Handle keyboard input."""
        if key == curses.KEY_LEFT:
            if self.cursor_pos > 0:
                self.cursor_pos -= 1
        elif key == curses.KEY_RIGHT:
            if self.cursor_pos < len(self.text):
                self.cursor_pos += 1
        elif key == curses.KEY_BACKSPACE or key == 127:
            if self.cursor_pos > 0:
                self.text = self.text[:self.cursor_pos-1] + self.text[self.cursor_pos:]
                self.cursor_pos -= 1
        elif key == curses.KEY_DC:  # Delete key
            if self.cursor_pos < len(self.text):
                self.text = self.text[:self.cursor_pos] + self.text[self.cursor_pos+1:]
        elif key == ord('\n') or key == curses.KEY_ENTER:
            # Save to history and clear
            if self.text:
                self.history.append(self.text)
                self.text = ""
                self.cursor_pos = 0
                return True  # Signal submission
        elif 32 <= key <= 126:  # Printable characters
            self.text = self.text[:self.cursor_pos] + chr(key) + self.text[self.cursor_pos:]
            self.cursor_pos += 1

        return False

    def get_text(self):
        """Get current text."""
        return self.text


def test_input_field(stdscr):
    """Test input field component."""
    # Setup
    stdscr.clear()
    curses.curs_set(1)  # Show cursor

    height, width = stdscr.getmaxyx()

    # Create windows
    output_height = height - 5
    output_win = curses.newwin(output_height, width, 0, 0)
    input_win = curses.newwin(1, width, output_height + 1, 0)
    status_win = curses.newwin(3, width, output_height + 2, 0)

    # Create input field
    input_field = SimpleInputField(input_win)

    # Output lines
    output_lines = ["Test 04: Input Field", "=" * 30, "", "Type text and press Enter to submit."]

    # Ensure screen is ready and do initial draw
    stdscr.refresh()

    # Initial draw before loop
    output_win.clear()
    for i, line in enumerate(output_lines[-output_height:]):
        if i < output_height:
            try:
                output_win.addstr(i, 0, line)
            except:
                pass
    output_win.refresh()

    status_win.clear()
    status_win.addstr(0, 0, "-" * width)
    status_win.addstr(1, 0, "←/→: Move cursor | Backspace: Delete | Enter: Submit | Ctrl-C: Quit")
    status_win.refresh()

    input_field.draw()
    stdscr.refresh()

    # Main loop
    while True:
        # Draw output
        output_win.clear()
        for i, line in enumerate(output_lines[-output_height:]):
            if i < output_height:
                try:
                    output_win.addstr(i, 0, line)
                except:
                    pass
        output_win.refresh()

        # Draw status
        status_win.clear()
        status_win.addstr(0, 0, "-" * width)
        status_win.addstr(1, 0, "←/→: Move cursor | Backspace: Delete | Enter: Submit | Ctrl-C: Quit")
        status_win.refresh()

        # Draw input
        input_field.draw()

        # Get input
        try:
            key = stdscr.getch()

            if input_field.handle_key(key):
                # Text was submitted
                submitted_text = input_field.history[-1] if input_field.history else ""
                output_lines.append(f"You typed: {submitted_text}")

        except KeyboardInterrupt:
            break

    return True


def main():
    """Run the test."""
    print("Test 04: Input Field")
    print("-" * 30)
    print("This test will show an input field.")
    print("Type text, use arrow keys to move cursor.")
    print("Press Enter to submit, Ctrl-C to quit.")
    print("\nPress Enter to start...")
    input()

    try:
        result = curses.wrapper(test_input_field)
        if result:
            print("✅ Input field test passed!")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())