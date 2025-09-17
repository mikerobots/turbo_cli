#!/usr/bin/env python3
"""
Test full_cli with mock LLM responses to debug UI display issues.
"""

import sys
import asyncio
import threading
from pathlib import Path
from unittest.mock import patch, AsyncMock

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.full_cli import FullCLI
from libs.llm_stream.api import LLMClient
from libs.ui import MessageType, StatusType


async def test_with_mock_response():
    """Test full CLI with mocked LLM response."""
    print("Starting Full CLI with mock responses...")

    # Create the app
    app = FullCLI()

    # Mock the LLM client to return a simple response
    def mock_send(self, messages, on_token):
        """Mock send method that simulates streaming."""
        print(f"[Mock LLM] Received {len(messages)} messages")

        # Simulate streaming response
        response = "Hello! I can see your message. The answer to 2+2 is 4."

        # Stream tokens
        for token in response.split():
            on_token(token + " ", is_complete=False)
            threading.Event().wait(0.01)  # Small delay

        # Mark complete
        on_token("", is_complete=True)
        print(f"[Mock LLM] Sent response: {response}")

    # Patch the LLM client
    with patch.object(LLMClient, 'send', mock_send):
        # Start the UI
        print("Starting UI...")
        app.ui.start()

        # Give UI time to initialize
        await asyncio.sleep(1)

        # Send a test message through the queue
        print("Queueing test input...")
        app.input_queue.put_nowait(('input', 'What is 2+2?'))

        # Process the queue
        print("Processing input...")
        try:
            # Run for a few seconds to see if messages appear
            for i in range(50):  # 5 seconds
                try:
                    event_type, data = await asyncio.wait_for(
                        app.input_queue.get(),
                        timeout=0.1
                    )

                    if event_type == 'input':
                        print(f"Processing input: {data}")
                        await app.process_input(data)
                    elif event_type == 'command':
                        command, args = data
                        await app.handle_command(command, args)

                except asyncio.TimeoutError:
                    await asyncio.sleep(0.1)
                    continue

        except KeyboardInterrupt:
            print("\nInterrupted by user")

        finally:
            print("Stopping UI...")
            app.ui.stop()


async def test_direct_ui_messages():
    """Test sending messages directly to UI."""
    print("\n=== Direct UI Message Test ===")

    app = FullCLI()

    # Don't start the UI thread, just test message sending
    print("Testing message display methods...")

    # These should queue messages
    app.ui.display_message("Test message 1", MessageType.INFO)
    app.ui.display_user_message("User test message")
    app.ui.display_assistant_message("Assistant test message")

    print(f"Queued messages: {len(app.ui._event_queue.queue)} events")

    # Check if messages were queued
    while not app.ui._event_queue.empty():
        event = app.ui._event_queue.get()
        print(f"Event: {event}")


async def main():
    """Run tests."""
    print("=" * 60)
    print("Full CLI Mock Test")
    print("=" * 60)

    # Test direct UI messages first
    await test_direct_ui_messages()

    print("\n" + "=" * 60)
    print("Testing with mock LLM response...")
    print("Note: This test requires a terminal that supports curses")
    print("=" * 60)

    # Test with mock response
    await test_with_mock_response()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()