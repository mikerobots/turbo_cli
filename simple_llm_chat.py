#!/usr/bin/env python3
"""
Simple interactive LLM chat - no UI dependencies, just terminal I/O
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base.llm_client import LLMClient, LLMConfig, Message


def main():
    """Simple interactive chat with LLM server"""
    print("=" * 50)
    print("Simple LLM Chat Client")
    print("=" * 50)
    
    # Create client
    config = LLMConfig(
        host="localhost",
        port=8080,
        endpoint="/v1/chat/completions",
        stream=True,
        max_tokens=2048,
        temperature=0.7
    )
    
    client = LLMClient(config)
    
    # Test connection
    print("Connecting to server...")
    if not client.test_connection():
        print("❌ Failed to connect to LLM server")
        print(f"   Make sure server is running at {config.host}:{config.port}")
        return
    
    print("✅ Connected to LLM server")
    print(f"   Server: {config.host}:{config.port}")
    print("\nType 'quit' or 'exit' to end the conversation")
    print("Type 'clear' to clear conversation history")
    print("-" * 50)
    
    # Conversation history
    messages = []
    
    # Get system prompt from config or use default
    system_prompt = client.get_system_prompt()
    if system_prompt:
        print(f"\n📝 Using system prompt from: {client.config.system_prompt_file or 'config'}")
    else:
        system_prompt = "You are a helpful assistant."
        print("\n📝 Using default system prompt")
    
    # Add system prompt
    messages.append(Message("system", system_prompt))
    
    while True:
        # Get user input
        print("\nYou: ", end="")
        user_input = input().strip()
        
        # Check for commands
        if user_input.lower() in ['quit', 'exit']:
            print("Goodbye!")
            break
        elif user_input.lower() == 'clear':
            messages = [Message("system", system_prompt)]
            print("Conversation cleared!")
            continue
        elif not user_input:
            continue
        
        # Add user message
        messages.append(Message("user", user_input))
        
        # Generate response
        print("Assistant: ", end="", flush=True)
        
        full_response = []
        
        def stream_callback(token: str):
            """Print streaming tokens"""
            print(token, end="", flush=True)
            full_response.append(token)
        
        try:
            # Get streaming response
            response = client.chat(
                messages,
                stream_callback=stream_callback,
                temperature=config.temperature,
                max_tokens=config.max_tokens
            )
            
            # Add assistant response to history
            messages.append(Message("assistant", "".join(full_response)))
            print()  # New line after response
            
        except KeyboardInterrupt:
            print("\n[Generation cancelled]")
            # Remove the incomplete user message
            if messages and messages[-1].role == "user":
                messages.pop()
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            # Remove the failed user message
            if messages and messages[-1].role == "user":
                messages.pop()
    
    client.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"Error: {e}")