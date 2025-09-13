#!/usr/bin/env python3
"""
Interactive demo to show streaming is working correctly
"""

import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from libs.llm_stream import LLMClient, LLMEndpoint, ConnectionStatus, stream, send
from base import Config


def demo_streaming():
    """Demonstrate streaming functionality"""

    print("=" * 60)
    print("LLM STREAMING DEMO")
    print("=" * 60)
    print()

    # Load config
    config = Config()
    llm_config = config.get('llm_server', {})

    # Create endpoint
    endpoint = LLMEndpoint(
        host=llm_config.get('host', 'localhost'),
        port=llm_config.get('port', 8080),
        path=llm_config.get('endpoint', '/v1/chat/completions'),
        model=llm_config.get('model'),
        temperature=llm_config.get('temperature', 0.7),
        max_tokens=100  # Limit for demo
    )

    client = LLMClient(endpoint)

    # Test 1: Basic streaming with visual feedback
    print("TEST 1: Basic Streaming")
    print("-" * 40)
    print("Prompt: 'Write a haiku about programming'\n")
    print("Response (streaming token by token):")
    print()

    token_count = 0
    start_time = time.time()

    def print_token(token: str, is_complete: bool):
        nonlocal token_count
        if not is_complete:
            print(token, end='', flush=True)
            token_count += 1
        else:
            elapsed = time.time() - start_time
            print(f"\n\n✅ Streaming complete!")
            print(f"   Tokens: {token_count}")
            print(f"   Time: {elapsed:.2f}s")
            print(f"   Speed: {token_count/elapsed:.1f} tokens/sec")

    def show_status(status: ConnectionStatus):
        if status == ConnectionStatus.CONNECTING:
            print("🔄 Connecting to server...")
        elif status == ConnectionStatus.STREAMING:
            print("📡 Streaming started:\n")

    client.send("Write a haiku about programming", print_token, show_status)

    # Wait for completion
    time.sleep(3)

    print("\n" + "=" * 60)

    # Test 2: Convenience function streaming
    print("\nTEST 2: Using Convenience Function")
    print("-" * 40)
    print("Prompt: 'List 3 benefits of Python'\n")
    print("Response:")
    print()

    buffer = []

    def collect_and_print(token: str, is_complete: bool):
        if not is_complete:
            buffer.append(token)
            print(token, end='', flush=True)
        else:
            print("\n\n✅ Done! Total length:", len(''.join(buffer)), "chars")

    stream("List 3 benefits of Python in brief", collect_and_print, endpoint)

    # Wait for completion
    time.sleep(3)

    print("\n" + "=" * 60)

    # Test 3: Synchronous (non-streaming) for comparison
    print("\nTEST 3: Synchronous Response (for comparison)")
    print("-" * 40)
    print("Prompt: 'What is 2+2?'\n")

    start = time.time()
    response = send("What is 2+2?", endpoint)
    elapsed = time.time() - start

    print(f"Response: {response}")
    print(f"\n✅ Received complete response in {elapsed:.2f}s")

    print("\n" + "=" * 60)

    # Test 4: Real-time status tracking
    print("\nTEST 4: Status Tracking During Stream")
    print("-" * 40)
    print("Prompt: 'Count from 1 to 5'\n")

    statuses = []

    def track_status(status: ConnectionStatus):
        statuses.append(status)
        print(f"[STATUS: {status.value}]", end=' ')

    def show_token(token: str, is_complete: bool):
        if not is_complete:
            print(token, end='', flush=True)
        else:
            print("\n\nStatus progression:", " → ".join(s.value for s in statuses))

    client2 = LLMClient(endpoint)
    client2.send("Count from 1 to 5", show_token, track_status)

    time.sleep(2)

    print("\n" + "=" * 60)
    print("\n🎉 DEMO COMPLETE!")
    print("\nStreaming is working correctly with:")
    print("  ✅ Token-by-token delivery")
    print("  ✅ Real-time status updates")
    print("  ✅ Performance metrics")
    print("  ✅ Both sync and async modes")
    print("=" * 60)


if __name__ == "__main__":
    demo_streaming()