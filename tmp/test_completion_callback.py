#!/usr/bin/env python3
"""
Test script for the new completion callback feature in llm_stream
"""

import sys
import os
from pathlib import Path
import time
import threading

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream import LLMClient, stream, LLMEndpoint
from libs.config_manager import load_config

# Event to track when completion callback is called
completion_event = threading.Event()
full_response_received = ""


def test_completion_callback():
    """Test the new completion callback functionality"""

    print("=" * 60)
    print("Testing Completion Callback Feature")
    print("=" * 60)

    # Load config for LLM settings
    config = load_config()
    llm_config = config.get("llm_server", {})

    # Create endpoint
    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=100  # Small for testing
    )

    # Test 1: Basic streaming with completion callback
    print("\nTest 1: Basic streaming with completion callback")
    print("-" * 40)

    tokens_received = []

    def on_token(token: str, is_complete: bool):
        """Handle streaming tokens"""
        if not is_complete:
            tokens_received.append(token)
            print(token, end="", flush=True)
        else:
            print("\n[Stream completed via is_complete flag]")

    def on_complete(full_response: str):
        """Handle complete response"""
        global full_response_received
        full_response_received = full_response
        print(f"\n[Completion callback called]")
        print(f"[Full response length: {len(full_response)} chars]")
        completion_event.set()

    # Send a simple request
    stream(
        "Write a haiku about Python programming in exactly 3 lines",
        on_token=on_token,
        endpoint=endpoint,
        on_complete=on_complete
    )

    # Wait for completion
    if completion_event.wait(timeout=30):
        print("\n✅ Completion callback was called successfully!")

        # Verify the full response matches accumulated tokens
        accumulated = "".join(tokens_received)
        if accumulated == full_response_received:
            print("✅ Full response matches accumulated tokens!")
        else:
            print("❌ Mismatch between accumulated tokens and full response")
            print(f"   Accumulated length: {len(accumulated)}")
            print(f"   Full response length: {len(full_response_received)}")
    else:
        print("❌ Timeout waiting for completion callback")

    print("\n" + "=" * 60)

    # Test 2: Multiple messages with completion callback
    print("\nTest 2: Using LLMClient directly with completion callback")
    print("-" * 40)

    completion_event.clear()
    client = LLMClient(endpoint)

    messages = [
        {"role": "system", "content": "You are a helpful assistant. Be very brief."},
        {"role": "user", "content": "What is 2+2? Answer in one word."}
    ]

    response_parts = []

    def on_token2(token: str, is_complete: bool):
        if not is_complete:
            response_parts.append(token)
            print(f"Token: '{token}'", end=" ")
        else:
            print("\n[Streaming finished]")

    def on_complete2(full_response: str):
        print(f"\n[Complete response]: {full_response}")
        completion_event.set()

    client.send(
        messages,
        response_callback=on_token2,
        completion_callback=on_complete2
    )

    if completion_event.wait(timeout=30):
        print("✅ Second test completed successfully!")
    else:
        print("❌ Second test timed out")

    print("\n" + "=" * 60)

    # Test 3: Backward compatibility (no completion callback)
    print("\nTest 3: Backward compatibility test (no completion callback)")
    print("-" * 40)

    complete_flag_seen = threading.Event()

    def on_token3(token: str, is_complete: bool):
        if not is_complete:
            print(token, end="", flush=True)
        else:
            print("\n[is_complete=True received]")
            complete_flag_seen.set()

    # Call without completion callback - should still work
    stream(
        "Say 'Hello' in one word",
        on_token=on_token3,
        endpoint=endpoint
    )

    if complete_flag_seen.wait(timeout=30):
        print("✅ Backward compatibility maintained!")
    else:
        print("❌ Backward compatibility test failed")

    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_completion_callback()
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()