#!/usr/bin/env python3
"""
Test 07: Combined Components
Test multiple components working together in a chat application.
"""

import curses
import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from libs.ui.base.components import MessageList, InputField, StatusBar, TextDisplay, Alignment


class SimpleChatUI:
    """Simple chat UI using our components."""

    def __init__(self, stdscr):
        """Initialize the chat UI."""
        self.stdscr = stdscr
        self.setup_colors()
        self.create_layout()
        self.setup_components()

    def setup_colors(self):
        """Initialize color pairs."""
        curses.start_color()
        curses.init_pair(1, curses.COLOR_CYAN, curses.COLOR_BLACK)    # User
        curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)   # Assistant
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # System
        curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)     # Error
        curses.init_pair(5, curses.COLOR_MAGENTA, curses.COLOR_BLACK) # Info

    def create_layout(self):
        """Create the window layout."""
        height, width = self.stdscr.getmaxyx()

        # Calculate dimensions
        self.info_height = 5
        self.status_height = 2
        self.input_height = 1
        self.message_height = height - self.info_height - self.status_height - self.input_height - 2

        # Create windows
        self.info_win = curses.newwin(self.info_height, width, 0, 0)
        self.message_win = curses.newwin(self.message_height, width, self.info_height + 1, 0)
        self.input_win = curses.newwin(self.input_height, width, height - self.status_height - self.input_height - 1, 0)
        self.status_win = curses.newwin(self.status_height, width, height - self.status_height, 0)

        # Draw separators
        sep_y = self.info_height
        self.stdscr.addstr(sep_y, 0, "─" * width)
        sep_y = height - self.status_height - self.input_height - 2
        self.stdscr.addstr(sep_y, 0, "─" * width)
        self.stdscr.refresh()

    def setup_components(self):
        """Setup UI components."""
        # Info display
        self.info = TextDisplay(self.info_win)
        self.info.add_line("Combined UI Test - Chat Application", 5)
        self.info.add_line("=" * 40, 5)
        self.info.add_line("Features: Message history, scrolling, input editing")
        self.info.add_line("Commands: /clear, /info, /help, /quit")

        # Message list
        self.messages = MessageList(self.message_win)
        self.messages.add_message("System", "Welcome to the Combined UI Test!", 3)
        self.messages.add_message("System", "This demonstrates multiple components working together.", 3)

        # Input field
        self.input = InputField(self.input_win, "> ")
        self.input.on_submit = self.handle_input

        # Status bar
        self.status = StatusBar(self.status_win)
        self.update_status("Ready")

        # State
        self.message_count = 0
        self.start_time = time.time()

    def handle_input(self, text: str):
        """Handle user input."""
        if not text:
            return

        # Add user message
        self.messages.add_message("User", text, 1)
        self.message_count += 1

        # Handle commands
        if text.startswith('/'):
            self.handle_command(text)
        else:
            # Simulate assistant response
            self.simulate_response(text)

        self.update_status(f"Messages: {self.message_count}")

    def handle_command(self, command: str):
        """Handle slash commands."""
        cmd = command.lower().split()[0]

        if cmd == '/clear':
            self.messages.messages.clear()
            self.messages.add_message("System", "Conversation cleared.", 3)
            self.message_count = 0

        elif cmd == '/info':
            uptime = int(time.time() - self.start_time)
            info_text = f"Uptime: {uptime}s | Messages: {self.message_count} | Components: 4"
            self.messages.add_message("System", info_text, 3)

        elif cmd == '/help':
            help_text = """Available commands:
/clear - Clear conversation
/info - Show session info
/help - Show this help
/quit - Exit application"""
            self.messages.add_message("System", help_text, 3)

        elif cmd == '/quit':
            raise KeyboardInterrupt

        else:
            self.messages.add_message("System", f"Unknown command: {cmd}", 4)

    def simulate_response(self, user_text: str):
        """Simulate an assistant response."""
        # Simple responses based on input
        if "hello" in user_text.lower():
            response = "Hello! How can I assist you today?"
        elif "test" in user_text.lower():
            response = "This is a test response. The UI components are working correctly!"
        elif "?" in user_text:
            response = "That's an interesting question. Let me think about it..."
        else:
            response = f"I received your message: '{user_text}'"

        self.messages.add_message("Assistant", response, 2)

    def update_status(self, text: str):
        """Update status bar."""
        help_text = "↑/↓: Scroll | Enter: Send | /help: Commands | Ctrl-C: Quit"
        full_status = f"{text} | {help_text}"
        self.status.set_text(full_status, Alignment.CENTER)

    def run(self):
        """Run the main UI loop."""
        # Ensure screen is ready and do initial draw
        self.stdscr.refresh()

        # Initial draw before loop
        self.info.draw()
        self.messages.draw()
        self.input.draw()
        self.status.draw()
        self.stdscr.refresh()

        while True:
            # Get input
            try:
                key = self.stdscr.getch()

                # Try input field first
                if not self.input.handle_key(key):
                    # Then try message list
                    if not self.messages.handle_key(key):
                        # Handle other keys
                        if key == 27:  # ESC
                            break

                # Redraw all components after handling input
                self.info.draw()
                self.messages.draw()
                self.input.draw()
                self.status.draw()

            except KeyboardInterrupt:
                break

        return True


def test_combined(stdscr):
    """Test combined components."""
    # Hide cursor initially
    curses.curs_set(1)

    # Create and run UI
    ui = SimpleChatUI(stdscr)
    return ui.run()


def main():
    """Run the test."""
    print("Test 07: Combined Components")
    print("-" * 30)
    print("This test demonstrates a complete chat UI with:")
    print("- Info panel (top)")
    print("- Message list (middle)")
    print("- Input field (bottom)")
    print("- Status bar")
    print("\nCommands: /clear, /info, /help, /quit")
    print("Press Enter to start...")
    input()

    try:
        result = curses.wrapper(test_combined)
        if result:
            print("✅ Combined UI test passed!")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())