#!/usr/bin/env python3
"""
Demonstration of how streaming works with tool calls.
Shows that the full response must be received before tool calls can be detected.
"""

import sys
import json
import time
import threading
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.llm_stream.api import LLMClient, LLMEndpoint
from libs.config_manager import load_config
from libs.response_parser import parse_response

def demonstrate_tool_call_streaming():
    """Show how tool calls are handled during streaming."""
    print("=" * 70)
    print("TOOL CALL STREAMING DEMONSTRATION")
    print("=" * 70)

    config = load_config()
    llm_config = config.get("llm_server", {})

    endpoint = LLMEndpoint(
        host=llm_config.get("host", "localhost"),
        port=llm_config.get("port", 8080),
        path=llm_config.get("endpoint", "/v1/chat/completions"),
        temperature=0.7,
        max_tokens=500
    )

    # Create a message that will trigger a tool call
    messages = [
        {"role": "system", "content": """You are a helpful assistant with access to tools.

When you need to use a tool, respond with:
<tool_call>
{"function": "calculate", "parameters": {"expression": "the math expression"}}
</tool_call>

Available tools:
- calculate: Performs mathematical calculations
  Parameters: expression (string) - The math expression to evaluate"""},
        {"role": "user", "content": "Calculate 15 * 23 for me"}
    ]

    client = LLMClient(endpoint)

    # Variables to track streaming behavior
    response_chunks = []
    response_text = ""
    complete_event = threading.Event()
    chunk_times = []
    tool_call_detected_time = None
    stream_start_time = time.time()

    def on_token(token: str, is_complete: bool):
        nonlocal response_text, tool_call_detected_time

        if not is_complete:
            # Record when each chunk arrives
            chunk_time = time.time() - stream_start_time
            response_chunks.append(token)
            chunk_times.append((chunk_time, token))

            # Show the token as it streams
            print(f"[{chunk_time:.2f}s] Token: '{token[:30]}{'...' if len(token) > 30 else ''}'")

            # Check if we can detect tool call early
            partial_response = ''.join(response_chunks)
            if "<tool_call>" in partial_response and tool_call_detected_time is None:
                tool_call_detected_time = time.time() - stream_start_time
                print(f"\n🔍 TOOL CALL TAG DETECTED at {tool_call_detected_time:.2f}s!")
                print(f"   But we can't parse it yet - response incomplete\n")

        else:
            response_text = ''.join(response_chunks)
            complete_event.set()
            print(f"\n✅ STREAMING COMPLETE at {time.time() - stream_start_time:.2f}s")

    print("\n📡 Starting stream...")
    print("-" * 50)

    # Start streaming
    client.send(messages, on_token)

    # Wait for completion
    if not complete_event.wait(timeout=10):
        print("⚠️ Timeout waiting for response!")
        response_text = ''.join(response_chunks)

    # Now try to parse the tool call
    print("\n" + "=" * 50)
    print("POST-STREAMING ANALYSIS")
    print("=" * 50)

    print(f"\n📝 Full response received ({len(response_text)} chars):")
    print("-" * 40)
    print(response_text)
    print("-" * 40)

    # Parse for tool calls
    try:
        parsed = parse_response(response_text, format_type='qwen')

        if parsed.has_tool_calls:
            print(f"\n✅ Tool calls successfully parsed:")
            for tc in parsed.tool_calls:
                print(f"   - Function: {tc.function}")
                print(f"     Parameters: {tc.parameters}")
        else:
            print("\n❌ No tool calls found in response")

    except Exception as e:
        print(f"\n❌ Failed to parse response: {e}")

    # Show timing analysis
    print("\n" + "=" * 50)
    print("TIMING ANALYSIS")
    print("=" * 50)

    if tool_call_detected_time:
        print(f"🔍 '<tool_call>' tag first appeared: {tool_call_detected_time:.2f}s")

    print(f"✅ Full response received: {time.time() - stream_start_time:.2f}s")
    print(f"📊 Total chunks received: {len(chunk_times)}")

    # Find when the closing tag would have appeared
    partial = ""
    closing_tag_time = None
    for chunk_time, token in chunk_times:
        partial += token
        if "</tool_call>" in partial and closing_tag_time is None:
            closing_tag_time = chunk_time
            break

    if closing_tag_time:
        print(f"🔍 '</tool_call>' closing tag appeared: {closing_tag_time:.2f}s")
        print(f"\n⏱️ Time before tool could be parsed: {closing_tag_time:.2f}s")

    print("\n" + "=" * 50)
    print("KEY FINDINGS")
    print("=" * 50)
    print("1. Tool calls stream as regular text tokens")
    print("2. We can detect '<tool_call>' early but can't parse until complete")
    print("3. Must wait for closing '</tool_call>' tag before execution")
    print("4. Current implementation waits for ENTIRE response before parsing")
    print("\n💡 POTENTIAL OPTIMIZATION:")
    print("   Could parse and execute tool calls as soon as '</tool_call>' appears,")
    print("   without waiting for the entire response to complete!")

def demonstrate_incremental_parsing():
    """Show how we could parse tool calls incrementally."""
    print("\n\n" + "=" * 70)
    print("INCREMENTAL PARSING DEMONSTRATION")
    print("=" * 70)

    # Simulate a streaming response with tool call
    simulated_chunks = [
        "I'll ",
        "calculate ",
        "that ",
        "for ",
        "you.\n\n",
        "<tool_call>\n",
        '{"function": ',
        '"calculate", ',
        '"parameters": ',
        '{"expression": ',
        '"15 * 23"',
        '}}\n',
        "</tool_call>\n\n",
        "Let me ",
        "compute ",
        "that ",
        "now..."
    ]

    print("\n📡 Simulating incremental streaming...")
    print("-" * 50)

    buffer = ""
    tool_calls_found = []

    for i, chunk in enumerate(simulated_chunks):
        buffer += chunk
        print(f"Chunk {i+1:2d}: '{chunk[:20]}{'...' if len(chunk) > 20 else ''}'")

        # Check if we have a complete tool call
        while "<tool_call>" in buffer and "</tool_call>" in buffer:
            start = buffer.find("<tool_call>")
            end = buffer.find("</tool_call>") + len("</tool_call>")

            tool_call_text = buffer[start:end]

            # Extract JSON from tool call
            json_start = tool_call_text.find("{")
            json_end = tool_call_text.rfind("}") + 1

            if json_start != -1 and json_end > json_start:
                try:
                    tool_json = json.loads(tool_call_text[json_start:json_end])
                    tool_calls_found.append(tool_json)
                    print(f"         ✅ TOOL CALL PARSED: {tool_json['function']}")
                    print(f"            Could execute NOW without waiting!")
                except json.JSONDecodeError:
                    print(f"         ⚠️ Invalid JSON in tool call")

            # Remove processed tool call from buffer
            buffer = buffer[:start] + buffer[end:]

    print("\n" + "=" * 50)
    print("RESULTS")
    print("=" * 50)
    print(f"Tool calls found and could be executed early: {len(tool_calls_found)}")
    for tc in tool_calls_found:
        print(f"  - {tc}")
    print(f"\nRemaining text after tool extraction: '{buffer.strip()}'")

    print("\n💡 This shows we COULD execute tools before the full response completes!")

if __name__ == "__main__":
    # Run demonstrations
    demonstrate_tool_call_streaming()
    demonstrate_incremental_parsing()