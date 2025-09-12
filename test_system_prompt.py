#!/usr/bin/env python3
"""
Test system prompt loading from markdown file
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base.llm_client import LLMClient, LLMConfig, Message


def test_system_prompt_loading():
    """Test loading system prompt from file"""
    print("=" * 50)
    print("Testing System Prompt Loading")
    print("=" * 50)
    
    # Test 1: Load from config (should auto-load from file)
    print("\n1. Loading from config.json...")
    client1 = LLMClient()  # Uses config.json
    
    if client1.config.system_prompt_file:
        print(f"   System prompt file: {client1.config.system_prompt_file}")
    
    system_prompt = client1.get_system_prompt()
    if system_prompt:
        print(f"   ✅ System prompt loaded ({len(system_prompt)} chars)")
        print(f"   First 100 chars: {system_prompt[:100]}...")
    else:
        print("   ❌ No system prompt loaded")
    
    # Test 2: Manual config with system prompt file
    print("\n2. Manual config with system prompt file...")
    config2 = LLMConfig(
        host="localhost",
        port=8080,
        system_prompt_file="system_prompt.md"
    )
    client2 = LLMClient(config2)
    
    system_prompt2 = client2.get_system_prompt()
    if system_prompt2:
        print(f"   ✅ System prompt loaded ({len(system_prompt2)} chars)")
    else:
        print("   ❌ No system prompt loaded")
    
    # Test 3: Test create_messages with auto system prompt
    print("\n3. Testing create_messages with auto system prompt...")
    messages = client2.create_messages("Hello")
    
    print(f"   Messages created: {len(messages)}")
    for msg in messages:
        if msg.role == "system":
            print(f"   ✅ System message included ({len(msg.content)} chars)")
            break
    else:
        print("   ❌ No system message found")
    
    # Test 4: Chat with system prompt
    print("\n4. Testing chat with system prompt...")
    
    messages = [
        Message("user", "In one sentence, what is your main purpose according to your instructions?")
    ]
    
    # Add system prompt from file
    if system_prompt2:
        messages.insert(0, Message("system", system_prompt2))
    
    try:
        response = client2.chat(messages, stream=False, max_tokens=100)
        print(f"   Response: {response[:200]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")


def check_log_file():
    """Check if system prompt loading is logged"""
    print("\n" + "=" * 50)
    print("Checking Log File")
    print("=" * 50)
    
    try:
        with open("logs/llm_client.log", "r") as f:
            lines = f.readlines()
            
        # Look for system prompt loading messages
        for line in lines[-20:]:  # Check last 20 lines
            if "system prompt" in line.lower():
                print(f"   Log: {line.strip()}")
    except Exception as e:
        print(f"   Could not read log: {e}")


def main():
    """Run tests"""
    test_system_prompt_loading()
    check_log_file()


if __name__ == "__main__":
    main()