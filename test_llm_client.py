#!/usr/bin/env python3
"""
Test script for LLM Client - standalone test without UI dependencies
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base.llm_client import LLMClient, LLMConfig, Message


def test_connection():
    """Test basic connection to LLM server"""
    print("=" * 50)
    print("Testing LLM Server Connection")
    print("=" * 50)
    
    # Create client with custom config
    config = LLMConfig(
        host="localhost",
        port=8080,
        endpoint="/v1/chat/completions",
        stream=True
    )
    
    client = LLMClient(config)
    
    # Test connection
    if client.test_connection():
        print("✅ Successfully connected to LLM server!")
        print(f"   Server: {config.host}:{config.port}")
    else:
        print("❌ Failed to connect to LLM server")
        print(f"   Expected server at: {config.host}:{config.port}")
        return False
    
    return True


def test_completion():
    """Test basic completion"""
    print("\n" + "=" * 50)
    print("Testing Basic Completion")
    print("=" * 50)
    
    config = LLMConfig(
        host="localhost",
        port=8080,
        completion_endpoint="/v1/completions",
        stream=False
    )
    
    client = LLMClient(config)
    
    prompt = "The capital of France is"
    print(f"Prompt: {prompt}")
    print("Response: ", end="")
    
    try:
        response = client.complete(prompt, max_tokens=20)
        print(response)
        return True
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_chat():
    """Test chat completion"""
    print("\n" + "=" * 50)
    print("Testing Chat Completion")
    print("=" * 50)
    
    config = LLMConfig(
        host="localhost",
        port=8080,
        endpoint="/v1/chat/completions",
        stream=False,
        max_tokens=100
    )
    
    client = LLMClient(config)
    
    messages = [
        Message("system", "You are a helpful assistant."),
        Message("user", "What is 2+2? Answer in one word.")
    ]
    
    print("Messages:")
    for msg in messages:
        print(f"  {msg.role}: {msg.content}")
    
    print("\nResponse: ", end="")
    
    try:
        response = client.chat(messages)
        print(response)
        return True
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_streaming():
    """Test streaming chat completion"""
    print("\n" + "=" * 50)
    print("Testing Streaming Chat")
    print("=" * 50)
    
    config = LLMConfig(
        host="localhost",
        port=8080,
        endpoint="/v1/chat/completions",
        stream=True,
        max_tokens=50
    )
    
    client = LLMClient(config)
    
    messages = [
        Message("user", "Count from 1 to 5.")
    ]
    
    print("User: Count from 1 to 5.")
    print("Assistant: ", end="", flush=True)
    
    tokens_received = []
    
    def stream_callback(token: str):
        """Callback for streaming tokens"""
        print(token, end="", flush=True)
        tokens_received.append(token)
    
    try:
        response = client.chat(messages, stream_callback=stream_callback)
        print()  # New line after streaming
        print(f"\nTokens received: {len(tokens_received)}")
        return True
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_conversation():
    """Test multi-turn conversation"""
    print("\n" + "=" * 50)
    print("Testing Multi-turn Conversation")
    print("=" * 50)
    
    config = LLMConfig(
        host="localhost",
        port=8080,
        endpoint="/v1/chat/completions",
        stream=False,
        max_tokens=100
    )
    
    client = LLMClient(config)
    
    # Build conversation
    messages = [
        Message("system", "You are a helpful math tutor."),
        Message("user", "What is 10 + 15?"),
    ]
    
    print("User: What is 10 + 15?")
    response1 = client.chat(messages)
    print(f"Assistant: {response1}")
    
    # Add response to conversation
    messages.append(Message("assistant", response1))
    messages.append(Message("user", "Now multiply that by 2."))
    
    print("\nUser: Now multiply that by 2.")
    response2 = client.chat(messages)
    print(f"Assistant: {response2}")
    
    return True


def main():
    """Run all tests"""
    print("LLM Client Test Suite")
    print("=" * 50)
    
    # Check if sseclient is installed
    try:
        import sseclient
        print("✅ sseclient-py is installed")
    except ImportError:
        print("❌ sseclient-py is not installed")
        print("   Please run: pip install sseclient-py")
        return
    
    # Run tests
    tests = [
        ("Connection Test", test_connection),
        ("Chat Test", test_chat),
        ("Streaming Test", test_streaming),
        # ("Completion Test", test_completion),  # Uncomment if server supports completion endpoint
        # ("Conversation Test", test_conversation),  # Uncomment for conversation test
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n❌ {name} failed with exception: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Summary")
    print("=" * 50)
    for name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{name}: {status}")
    
    passed = sum(1 for _, s in results if s)
    total = len(results)
    print(f"\nTotal: {passed}/{total} tests passed")


if __name__ == "__main__":
    main()