#!/usr/bin/env python3
"""
Debug script to test UI message display.
"""

import sys
import time
import threading
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.ui import UIController, UIConfig, MessageType, StatusType, UIEventHandler


class TestEventHandler(UIEventHandler):
    """Simple test event handler."""

    def on_user_input(self, text: str, metadata=None):
        print(f"[Handler] User input: {text}")

    def on_command(self, command: str, args):
        print(f"[Handler] Command: /{command} {args}")

    def on_cancel(self):
        print("[Handler] Cancel pressed")


def test_ui():
    """Test UI message display."""
    print("Starting UI test...")

    # Create UI with config
    config = UIConfig(
        title="UI Debug Test",
        show_status=True,
        command_prefix="/",
    )

    handler = TestEventHandler()
    ui = UIController(config=config, event_handler=handler)

    try:
        # Start UI
        print("Starting UI...")
        ui.start()

        # Give UI time to initialize
        time.sleep(0.5)

        # Send test messages
        print("Sending test messages...")
        ui.display_message("Test message 1: Hello World!", MessageType.INFO)
        time.sleep(0.5)

        ui.display_user_message("This is a user message")
        time.sleep(0.5)

        ui.display_assistant_message("This is an AI response")
        time.sleep(0.5)

        ui.update_status(StatusType.GENERATING, "Generating response...")
        time.sleep(0.5)

        # Test streaming
        ui.stream_assistant_message("Streaming ")
        time.sleep(0.2)
        ui.stream_assistant_message("message ")
        time.sleep(0.2)
        ui.stream_assistant_message("test...")
        time.sleep(0.5)

        ui.display_message("✅ Test complete!", MessageType.SUCCESS)

        print("Messages sent. UI should be displaying them.")
        print("Press Ctrl+C to exit...")

        # Keep running
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nStopping UI...")
    finally:
        ui.stop()
        print("UI stopped.")


if __name__ == "__main__":
    test_ui()