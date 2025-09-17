#!/usr/bin/env python3
"""
Debug script for testing streaming functionality in simple_cli.
This will help identify where streaming might be failing.
"""

import sys
import json
import asyncio
import threading
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream import stream, send, LLMEndpoint
from libs.llm_stream.api import LLMClient
from libs.config_manager import load_config
from libs.logging_manager import create_logger, info, error, debug, LogLevel

# Initialize logging
create_logger("streaming_debug", level=LogLevel.DEBUG)
create_logger("llm_client", level=LogLevel.DEBUG)

def test_basic_streaming():
    """Test basic streaming functionality."""
    print("\n=== TEST 1: Basic Streaming Test ===")
    print("Testing the stream() function with a simple prompt...")

    config = load_config()
    llm_config = config.get("llm_server", {})

    # Create endpoint
    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=100
    )

    # Test with basic stream function
    response_chunks = []

    def on_token(token: str, is_complete: bool):
        if not is_complete:
            response_chunks.append(token)
            print(f"[CHUNK]: '{token}'", end="")
        else:
            print("\n[COMPLETE]")
            print(f"Full response: {''.join(response_chunks)}")

    print(f"Endpoint: {endpoint.host}:{endpoint.port}{endpoint.path}")
    stream("What is 2+2? Answer in one sentence.", on_token, endpoint=endpoint)

    return len(response_chunks) > 0

def test_async_streaming():
    """Test async streaming with LLMClient."""
    print("\n=== TEST 2: Async LLMClient Streaming Test ===")
    print("Testing LLMClient.send() with threading...")

    config = load_config()
    llm_config = config.get("llm_server", {})

    # Create endpoint
    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=100
    )

    # Create client
    client = LLMClient(endpoint)

    # Prepare messages
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is 3+3? Answer in one sentence."}
    ]

    # Use threading event for completion
    complete_event = threading.Event()
    response_chunks = []
    response_text = ""

    def on_token(token: str, is_complete: bool):
        nonlocal response_text
        if not is_complete:
            response_chunks.append(token)
            print(f"[ASYNC CHUNK]: '{token}'", end="")
        else:
            response_text = ''.join(response_chunks)
            print(f"\n[ASYNC COMPLETE]")
            print(f"Full response: {response_text}")
            complete_event.set()

    print(f"Sending to: {endpoint.host}:{endpoint.port}{endpoint.path}")
    print(f"Messages: {json.dumps(messages, indent=2)}")

    # Start streaming
    client.send(messages, on_token)

    # Wait for completion
    if not complete_event.wait(timeout=10):
        print("[ERROR] Timeout waiting for response!")
        print(f"Partial response: {''.join(response_chunks)}")
        return False

    return len(response_text) > 0

def test_streaming_with_real_time_output():
    """Test streaming with real-time output like in simple_cli."""
    print("\n=== TEST 3: Real-time Streaming Output Test ===")
    print("Testing streaming with real-time character output...")

    config = load_config()
    llm_config = config.get("llm_server", {})

    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=200
    )

    client = LLMClient(endpoint)

    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Count from 1 to 10 slowly, with a brief description for each number."}
    ]

    complete_event = threading.Event()
    response_chunks = []

    def on_token(token: str, is_complete: bool):
        if not is_complete:
            response_chunks.append(token)
            # Real-time output
            print(token, end="", flush=True)
        else:
            complete_event.set()
            print("\n[STREAM COMPLETE]")

    print("Starting real-time stream...")
    print("-" * 40)

    start_time = time.time()
    client.send(messages, on_token)

    if not complete_event.wait(timeout=30):
        print("\n[ERROR] Timeout!")
        return False

    elapsed = time.time() - start_time
    print(f"\nStreaming took {elapsed:.2f} seconds")
    print(f"Total characters received: {len(''.join(response_chunks))}")

    return True

def test_stream_interruption():
    """Test what happens when streaming is interrupted."""
    print("\n=== TEST 4: Stream Interruption Test ===")
    print("Testing behavior when stream times out early...")

    config = load_config()
    llm_config = config.get("llm_server", {})

    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=1000  # Large response
    )

    client = LLMClient(endpoint)

    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Write a long story about a robot. Make it at least 500 words."}
    ]

    complete_event = threading.Event()
    response_chunks = []
    chunk_count = 0

    def on_token(token: str, is_complete: bool):
        nonlocal chunk_count
        if not is_complete:
            chunk_count += 1
            response_chunks.append(token)
            # Only print first 10 chunks to avoid clutter
            if chunk_count <= 10:
                print(f"Chunk {chunk_count}: '{token[:20]}...'")
        else:
            complete_event.set()
            print(f"[COMPLETE after {chunk_count} chunks]")

    print("Starting long stream with 3-second timeout...")
    client.send(messages, on_token)

    # Wait for only 3 seconds
    if not complete_event.wait(timeout=3):
        print(f"[TIMEOUT] Received {chunk_count} chunks before timeout")
        print(f"Partial response length: {len(''.join(response_chunks))} characters")
        return True  # This is expected behavior

    print(f"Stream completed naturally with {chunk_count} chunks")
    return True

def main():
    """Run all streaming tests."""
    print("=" * 50)
    print("STREAMING DEBUG TESTS")
    print("=" * 50)

    # Check if LLM server is accessible
    import requests
    config = load_config()
    llm_config = config.get("llm_server", {})

    try:
        url = f"http://{llm_config.get('host', 'localhost')}:{llm_config.get('port', 8080)}/health"
        print(f"\nChecking LLM server at {url}...")
        response = requests.get(url, timeout=2)
        print(f"Server health check: {response.status_code}")
    except Exception as e:
        print(f"Warning: Could not reach LLM server: {e}")
        print("Make sure your LLM server is running!")
        print(f"Expected at: {llm_config.get('host', 'localhost')}:{llm_config.get('port', 8080)}")
        return

    # Run tests
    tests = [
        ("Basic Streaming", test_basic_streaming),
        ("Async LLMClient", test_async_streaming),
        ("Real-time Output", test_streaming_with_real_time_output),
        ("Stream Interruption", test_stream_interruption)
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, "PASS" if result else "FAIL"))
        except Exception as e:
            print(f"\n[ERROR in {name}]: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, "ERROR"))

    # Print summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    for name, status in results:
        print(f"{name:.<30} {status}")

    # Check logs
    print("\n" + "=" * 50)
    print("CHECK LOGS")
    print("=" * 50)
    print("Log files to check for more details:")
    print("- logs/streaming_debug.log")
    print("- logs/llm_client.log")
    print("- logs/cli.log")

if __name__ == "__main__":
    main()