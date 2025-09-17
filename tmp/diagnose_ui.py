#!/home/mike/cli/venv/bin/python3
"""
Diagnostic script to check why UI isn't displaying responses.
Run this directly in a terminal: python3 tmp/diagnose_ui.py
"""

import sys
import asyncio
import time
import threading
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.full_cli import FullCLI
from libs.ui import MessageType, StatusType
from libs.logging_manager import create_logger, info, debug, LogLevel


async def diagnose_ui():
    """Diagnose UI display issues."""
    print("=" * 60)
    print("UI Diagnostic Tool")
    print("=" * 60)

    # Create verbose logging
    create_logger("ui_diag", level=LogLevel.DEBUG)

    print("\n1. Creating Full CLI instance...")
    app = FullCLI()
    print("   ✓ App created")

    print("\n2. Starting UI controller...")
    app.ui.start()
    time.sleep(1)  # Give UI time to initialize
    print("   ✓ UI started")

    print("\n3. Checking UI thread...")
    if app.ui._ui_thread and app.ui._ui_thread.is_alive():
        print("   ✓ UI thread is running")
    else:
        print("   ✗ UI thread is NOT running!")
        return

    print("\n4. Sending test messages to UI...")

    # Test different message types
    messages = [
        ("Welcome message", MessageType.SUCCESS, "🚀 Welcome to UI Diagnostic"),
        ("Info message", MessageType.INFO, "This is an info message"),
        ("User message", MessageType.USER, "User: Test input"),
        ("Assistant message", MessageType.ASSISTANT, "AI: Test response"),
        ("Error message", MessageType.ERROR, "❌ Test error message"),
    ]

    for name, msg_type, content in messages:
        print(f"   - Sending {name}...")
        if msg_type == MessageType.USER:
            app.ui.display_user_message(content)
        elif msg_type == MessageType.ASSISTANT:
            app.ui.display_assistant_message(content)
        else:
            app.ui.display_message(content, msg_type)
        time.sleep(0.5)

    print("\n5. Checking event queue...")
    queue_size = app.ui._event_queue.qsize()
    print(f"   Event queue has {queue_size} items")

    print("\n6. Testing status updates...")
    app.ui.update_status(StatusType.IDLE, "Ready")
    time.sleep(0.5)
    app.ui.update_status(StatusType.GENERATING, "Generating...")
    time.sleep(0.5)

    print("\n7. Testing direct UI access...")
    if hasattr(app.ui, '_ui') and app.ui._ui:
        print("   ✓ UI object exists")
        if hasattr(app.ui._ui, 'text_buffer'):
            buffer_lines = len(app.ui._ui.text_buffer.lines) if hasattr(app.ui._ui.text_buffer, 'lines') else 0
            print(f"   Text buffer has {buffer_lines} lines")
    else:
        print("   ✗ UI object not initialized!")

    print("\n8. Simulating user input through queue...")
    app.input_queue.put_nowait(('input', 'Test message from diagnostic'))

    # Process the queue briefly
    try:
        event_type, data = await asyncio.wait_for(app.input_queue.get(), timeout=1)
        print(f"   Got event: {event_type} - {data}")

        # Don't actually process (would call LLM)
        # Just show it was received
        app.ui.display_user_message(f"Diagnostic test: {data}")

    except asyncio.TimeoutError:
        print("   No events in queue")

    print("\n" + "=" * 60)
    print("Diagnostic complete!")
    print("Check your terminal for displayed messages.")
    print("Press Ctrl+C to exit...")
    print("=" * 60)

    # Keep running so user can see the UI
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
        app.ui.stop()


if __name__ == "__main__":
    try:
        asyncio.run(diagnose_ui())
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()