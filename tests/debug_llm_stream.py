#!/usr/bin/env python3
"""Debug script to test LLM stream API directly"""

import sys
import time
import threading
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from libs.llm_stream import LLMClient, LLMEndpoint, ConnectionStatus
from base import Config, get_logger

# Set up logging
logger = get_logger()

def main():
    print("=== LLM Stream Debug Test ===\n")

    # Load config
    config = Config()
    llm_config = config.get('llm_server', {})

    print(f"Config loaded:")
    print(f"  Host: {llm_config.get('host', 'localhost')}")
    print(f"  Port: {llm_config.get('port', 8080)}")
    print(f"  Endpoint: {llm_config.get('endpoint', '/v1/chat/completions')}")
    print()

    # Create endpoint
    endpoint = LLMEndpoint(
        host=llm_config.get('host', 'localhost'),
        port=llm_config.get('port', 8080),
        path=llm_config.get('endpoint', '/v1/chat/completions'),
        model=llm_config.get('model'),
        temperature=llm_config.get('temperature', 0.7),
        max_tokens=llm_config.get('max_tokens', 2048)
    )

    print(f"Endpoint URL: {endpoint.url}")
    print()

    # Test connection
    client = LLMClient(endpoint)
    print("Testing connection...")
    connected = client.test_connection()
    print(f"Connection test: {'✅ Success' if connected else '❌ Failed'}")
    print()

    if not connected:
        print("Server not available. Exiting.")
        return

    # Test simple synchronous send
    print("Testing synchronous send...")
    print("Sending: 'What is 2+2?'")

    try:
        response = client.send_sync("What is 2+2?")
        print(f"Response length: {len(response)} characters")
        print(f"Response: {response[:200]}{'...' if len(response) > 200 else ''}")
    except Exception as e:
        print(f"Error: {e}")
        logger.log_error(f"Sync send failed: {e}")
    print()

    # Test streaming
    print("Testing streaming...")
    print("Sending: 'Count from 1 to 3'")

    tokens = []
    statuses = []
    complete = threading.Event()

    def on_token(token: str, is_complete: bool):
        if not is_complete:
            tokens.append(token)
            print(f"Token: '{token}'")
        else:
            print("Streaming complete!")
            complete.set()

    def on_status(status: ConnectionStatus):
        statuses.append(status)
        print(f"Status: {status.value}")

    try:
        client.send("Count from 1 to 3", on_token, on_status)

        # Wait for completion
        if complete.wait(timeout=10):
            print(f"\nReceived {len(tokens)} tokens")
            print(f"Full response: {''.join(tokens)[:200]}{'...' if len(''.join(tokens)) > 200 else ''}")
            print(f"Status updates: {[s.value for s in statuses]}")
        else:
            print("Timeout waiting for response")
    except Exception as e:
        print(f"Error: {e}")
        logger.log_error(f"Streaming failed: {e}")

    print()

    # Check response metadata
    print("Response metadata:")
    metadata = client.get_last_response()
    print(f"  Complete: {metadata.is_complete}")
    print(f"  Tokens generated: {metadata.tokens_generated}")
    print(f"  Time elapsed: {metadata.time_elapsed:.2f}s")
    print(f"  Content length: {len(metadata.content)}")

    print("\n=== Debug Test Complete ===")

if __name__ == "__main__":
    main()