#!/usr/bin/env python3
"""
Example demonstrating the simplified LLM Stream API

Shows the three core patterns:
1. Send data
2. Check status
3. Receive responses with callbacks
"""

import sys
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream import (
    LLMClient,
    LLMEndpoint,
    ConnectionStatus,
    send,
    stream,
    test
)


def example_1_simple_send():
    """Example 1: Simple synchronous send"""
    print("\n=== Example 1: Simple Send ===")

    # One-line send and receive
    response = send("What is 2+2?")
    print(f"Response: {response}")


def example_2_streaming_with_callbacks():
    """Example 2: Streaming with callbacks"""
    print("\n=== Example 2: Streaming with Callbacks ===")

    # Define callback to handle tokens
    def on_token(token: str, is_complete: bool):
        if not is_complete:
            print(token, end="", flush=True)
        else:
            print("\n[Stream completed!]")

    # Stream the response
    stream("Tell me a very short joke", on_token)

    # Wait for completion
    time.sleep(3)


def example_3_full_control():
    """Example 3: Full control with status monitoring"""
    print("\n=== Example 3: Full Control with Status ===")

    # Configure endpoint
    endpoint = LLMEndpoint(
        host="localhost",
        port=8080,
        temperature=0.5,
        max_tokens=100
    )

    # Create client
    client = LLMClient(endpoint)

    # Status callback
    def on_status(status: ConnectionStatus):
        print(f"[Status: {status.value}]")

    # Response callback
    collected_response = []

    def on_response(token: str, is_complete: bool):
        if not is_complete:
            collected_response.append(token)
            print(token, end="", flush=True)
        else:
            print(f"\n[Complete! Total tokens: {len(collected_response)}]")

    # Send with both callbacks
    client.send(
        "What is the capital of France?",
        on_response,
        on_status
    )

    # Monitor status
    time.sleep(0.5)
    current_status = client.check_status()
    print(f"Current status: {current_status.value}")

    # Wait for completion
    time.sleep(3)

    # Get response metadata
    metadata = client.get_last_response()
    print(f"Time elapsed: {metadata.time_elapsed:.2f}s")
    print(f"Tokens generated: {metadata.tokens_generated}")


def example_4_conversation():
    """Example 4: Multi-turn conversation"""
    print("\n=== Example 4: Conversation ===")

    client = LLMClient()

    # First message
    messages = [
        {"role": "system", "content": "You are a helpful assistant. Be concise."},
        {"role": "user", "content": "What's the largest planet?"}
    ]

    print("User: What's the largest planet?")
    print("Assistant: ", end="")
    response1 = client.send_sync(messages)
    print(response1)

    # Add response to conversation
    messages.append({"role": "assistant", "content": response1})
    messages.append({"role": "user", "content": "How many moons does it have?"})

    print("\nUser: How many moons does it have?")
    print("Assistant: ", end="")
    response2 = client.send_sync(messages)
    print(response2)


def example_5_test_connection():
    """Example 5: Test connection before sending"""
    print("\n=== Example 5: Connection Testing ===")

    # Test default endpoint
    if test():
        print("✅ Default endpoint (localhost:8080) is available")
    else:
        print("❌ Default endpoint is not available")

    # Test custom endpoint
    custom = LLMEndpoint(host="myserver", port=9090)
    if test(custom):
        print("✅ Custom endpoint is available")
    else:
        print("❌ Custom endpoint is not available")


def main():
    """Run all examples"""
    print("LLM Stream API Examples")
    print("=" * 50)

    # Check connection first
    if not test():
        print("⚠️  Warning: LLM server not available at localhost:8080")
        print("   Some examples may fail")
        print("   Start your llama.cpp server first:")
        print("   ./server -m model.gguf --port 8080")
        print()

    try:
        example_1_simple_send()
    except Exception as e:
        print(f"Example 1 failed: {e}")

    try:
        example_2_streaming_with_callbacks()
    except Exception as e:
        print(f"Example 2 failed: {e}")

    try:
        example_3_full_control()
    except Exception as e:
        print(f"Example 3 failed: {e}")

    try:
        example_4_conversation()
    except Exception as e:
        print(f"Example 4 failed: {e}")

    example_5_test_connection()

    print("\n" + "=" * 50)
    print("Examples completed!")


if __name__ == "__main__":
    main()