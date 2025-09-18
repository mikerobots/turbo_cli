#!/usr/bin/env python3
"""
Test that the completion callback integration works in full_cli's stream_response method
"""

import sys
import os
from pathlib import Path
import asyncio
import threading

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream import LLMClient, LLMEndpoint, CompletionCallback
from libs.config_manager import load_config

async def test_completion_callback():
    """Test that the new completion callback works with async/await"""
    print("Testing completion callback with async/await pattern...")

    # Load config
    config = load_config()
    llm_config = config.get("llm_server", {})

    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=50
    )

    client = LLMClient(endpoint)

    messages = [
        {"role": "system", "content": "You are a helpful assistant. Be very brief."},
        {"role": "user", "content": "What is 2+2? Answer in one word."}
    ]

    complete_event = asyncio.Event()
    response_received = ""

    def on_token(token: str, is_complete: bool):
        """Handle streaming tokens"""
        if not is_complete:
            print(token, end="", flush=True)

    async def on_complete_async(full_response: str):
        """Async completion handler"""
        nonlocal response_received
        response_received = full_response
        print(f"\n\n✅ Async completion callback received: {len(full_response)} chars")
        await asyncio.sleep(0.1)  # Simulate async processing
        complete_event.set()

    def on_complete_sync(full_response: str):
        """Sync wrapper for async completion callback"""
        # Create a new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(on_complete_async(full_response))
        finally:
            loop.close()

    # Send with completion callback
    print("Sending message...")
    client.send(
        messages,
        response_callback=on_token,
        completion_callback=on_complete_sync
    )

    # Wait for completion
    await asyncio.sleep(5)  # Give time for response

    if response_received:
        print(f"✅ Test passed! Received: '{response_received}'")
    else:
        print("❌ Test failed - no response received")

def main():
    """Run the async test"""
    print("=" * 60)
    print("Testing Full CLI Completion Callback Integration")
    print("=" * 60)

    # Run the async test
    asyncio.run(test_completion_callback())

    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)

if __name__ == "__main__":
    main()