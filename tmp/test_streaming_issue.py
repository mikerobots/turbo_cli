#!/usr/bin/env python3
"""
Specific test to identify why stream() function returns incorrect results.
"""

import sys
import json
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream import stream, send, LLMEndpoint
from libs.llm_stream.api import LLMClient
from libs.config_manager import load_config

def test_stream_vs_client():
    """Compare stream() function with direct LLMClient usage."""
    print("=" * 60)
    print("STREAM() vs LLMClient COMPARISON TEST")
    print("=" * 60)

    config = load_config()
    llm_config = config.get("llm_server", {})

    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=50
    )

    # Test 1: Using stream() function
    print("\n1. Testing stream() function:")
    print("-" * 40)
    stream_result = []

    def stream_callback(token: str, is_complete: bool):
        if not is_complete:
            stream_result.append(token)
        else:
            print(f"Stream result: {''.join(stream_result)}")

    print("Calling: stream('What is 2+2?', callback, endpoint)")
    stream("What is 2+2?", stream_callback, endpoint=endpoint)
    time.sleep(2)  # Wait for response

    # Test 2: Using LLMClient with string
    print("\n2. Testing LLMClient.send() with string:")
    print("-" * 40)
    client_string_result = []

    def client_string_callback(token: str, is_complete: bool):
        if not is_complete:
            client_string_result.append(token)
        else:
            print(f"Client string result: {''.join(client_string_result)}")

    client = LLMClient(endpoint)
    print("Calling: client.send('What is 2+2?', callback)")
    client.send("What is 2+2?", client_string_callback)
    time.sleep(2)  # Wait for response

    # Test 3: Using LLMClient with messages list (no system prompt)
    print("\n3. Testing LLMClient.send() with messages (no system):")
    print("-" * 40)
    client_msgs_result = []

    def client_msgs_callback(token: str, is_complete: bool):
        if not is_complete:
            client_msgs_result.append(token)
        else:
            print(f"Client messages result: {''.join(client_msgs_result)}")

    messages = [
        {"role": "user", "content": "What is 2+2?"}
    ]
    client2 = LLMClient(endpoint)
    print(f"Calling: client.send({json.dumps(messages)}, callback)")
    client2.send(messages, client_msgs_callback)
    time.sleep(2)  # Wait for response

    # Test 4: Using LLMClient with system prompt
    print("\n4. Testing LLMClient.send() with system prompt:")
    print("-" * 40)
    client_system_result = []

    def client_system_callback(token: str, is_complete: bool):
        if not is_complete:
            client_system_result.append(token)
        else:
            print(f"Client with system result: {''.join(client_system_result)}")

    messages_with_system = [
        {"role": "system", "content": "You are a helpful assistant that answers math questions."},
        {"role": "user", "content": "What is 2+2?"}
    ]
    client3 = LLMClient(endpoint)
    print(f"Calling: client.send(messages_with_system, callback)")
    client3.send(messages_with_system, client_system_callback)
    time.sleep(2)  # Wait for response

    # Test 5: Check what stream() actually sends
    print("\n5. Analyzing what stream() sends internally:")
    print("-" * 40)

    # Let's monkey-patch to see what's being sent
    original_send = LLMClient.send
    captured_data = []

    def debug_send(self, data, response_callback, status_callback=None):
        captured_data.append(data)
        print(f"Data being sent by stream(): {json.dumps(data, indent=2)}")
        return original_send(self, data, response_callback, status_callback)

    LLMClient.send = debug_send

    dummy_result = []
    def dummy_callback(token: str, is_complete: bool):
        if not is_complete:
            dummy_result.append(token)
        else:
            print(f"Result: {''.join(dummy_result)}")

    stream("What is 3+3?", dummy_callback, endpoint=endpoint)
    time.sleep(2)

    # Restore original
    LLMClient.send = original_send

    # Summary
    print("\n" + "=" * 60)
    print("ANALYSIS SUMMARY")
    print("=" * 60)
    print(f"1. stream() function result: {''.join(stream_result)[:50]}...")
    print(f"2. LLMClient with string: {''.join(client_string_result)[:50]}...")
    print(f"3. LLMClient with messages (no system): {''.join(client_msgs_result)[:50]}...")
    print(f"4. LLMClient with system prompt: {''.join(client_system_result)[:50]}...")
    print("\nConclusion:")
    print("- stream() and LLMClient.send(string) should produce same results")
    print("- System prompt affects the response format and content")
    print("- The issue in Test 1 might be that stream() doesn't wait properly")

if __name__ == "__main__":
    test_stream_vs_client()