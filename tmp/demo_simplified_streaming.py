#!/usr/bin/env python3
"""
Demonstration of how the new completion callback simplifies streaming code.
Compare this with the complex logic in full_cli.py lines 570-641.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream import LLMClient, LLMEndpoint
from libs.config_manager import load_config
from libs.response_parser import parse_response


def demo_simplified_streaming():
    """Show how completion callback simplifies the streaming logic"""

    print("=" * 60)
    print("BEFORE: Complex token accumulation with threading")
    print("=" * 60)

    # This is how full_cli.py currently handles it (simplified)
    print("""
    # Old approach from full_cli.py:
    complete_event = threading.Event()
    response_chunks = []

    def on_token(token: str, is_complete: bool):
        if not is_complete:
            response_chunks.append(token)
            # Complex UI update logic here...
            if len(response_chunks) % 200 == 0:
                # Check for repetition
                current_text = ''.join(response_chunks)
                # More complex logic...
        else:
            full_response = ''.join(response_chunks)
            # Process the response
            complete_event.set()

    client.send(messages, on_token)
    complete_event.wait()

    # Then process the response
    response_text = ''.join(response_chunks)
    await process_response(response_text)
    """)

    print("\n" + "=" * 60)
    print("AFTER: Clean separation with completion callback")
    print("=" * 60)

    # Load config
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

    # New simplified approach
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Write a Python function that adds two numbers. Keep it simple."}
    ]

    print("\n--- New Simplified Approach ---\n")

    def on_streaming_token(token: str, is_complete: bool):
        """Handle UI updates during streaming - simple and focused"""
        if not is_complete:
            # Just update UI, no complex state management
            print(token, end="", flush=True)

    def on_response_complete(full_response: str):
        """Handle complete response - all processing in one place"""
        print("\n\n[Response Complete - Processing...]")

        # Now we can cleanly process the full response
        # without worrying about accumulation or threading

        # 1. Parse for tool calls
        parsed = parse_response(full_response, format_type='qwen')
        if parsed.has_tool_calls:
            print(f"✓ Found {len(parsed.tool_calls)} tool calls")

        # 2. Check response length
        print(f"✓ Response length: {len(full_response)} characters")

        # 3. Extract TODOs (example)
        if "def " in full_response:
            print("✓ Found function definition")

        # 4. Update conversation history
        print("✓ Ready to update conversation history")

        print("\n[All processing completed cleanly!]")

    # Send with both callbacks - clean separation of concerns
    client.send(
        messages,
        response_callback=on_streaming_token,  # UI updates
        completion_callback=on_response_complete  # Processing
    )

    # No need for event.wait() or complex state management!
    # The callbacks handle everything cleanly

    print("\n" + "=" * 60)
    print("Benefits of the new approach:")
    print("=" * 60)
    print("""
    1. ✓ No manual token accumulation
    2. ✓ No threading.Event() needed
    3. ✓ Clean separation: streaming UI vs processing
    4. ✓ Simpler error handling
    5. ✓ Easier to test and debug
    6. ✓ Full response available immediately for processing
    7. ✓ Backward compatible - old code still works
    """)


if __name__ == "__main__":
    import time

    try:
        demo_simplified_streaming()

        # Give time for async operations to complete
        print("\nWaiting for async operations to complete...")
        time.sleep(5)

        print("\nDemo completed successfully!")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()