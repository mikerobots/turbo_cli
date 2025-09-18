#!/usr/bin/env python3
"""
Test the context compaction functionality.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.messaging import ConversationManager


def test_conversation_manager():
    """Test conversation manager with multiple messages."""
    print("Testing ConversationManager:")
    print("-" * 50)

    manager = ConversationManager()

    # Add multiple messages to simulate a conversation
    messages = [
        ("user", "Hello, I need help with Python"),
        ("assistant", "I'd be happy to help you with Python. What specific topic or problem are you working on?"),
        ("user", "I want to learn about decorators"),
        ("assistant", "Decorators are a powerful Python feature. They allow you to modify or enhance functions without changing their code."),
        ("user", "Can you show me an example?"),
        ("assistant", """Here's a simple decorator example:

```python
def timer_decorator(func):
    import time
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"{func.__name__} took {end-start:.4f} seconds")
        return result
    return wrapper

@timer_decorator
def slow_function():
    time.sleep(1)
    return "Done!"
```"""),
        ("user", "That's helpful! Now tell me about async programming"),
        ("assistant", "Async programming in Python allows you to write concurrent code using async/await syntax."),
        ("user", "What about error handling?"),
        ("assistant", "Error handling in Python uses try/except blocks to catch and handle exceptions gracefully."),
    ]

    # Add messages
    for role, content in messages:
        if role == "user":
            manager.add_user_message(content)
        else:
            manager.add_assistant_message(content)

    # Display current conversation
    all_messages = manager.get_all_messages()
    print(f"Total messages: {len(all_messages)}")
    print(f"Total characters: {sum(len(m['content']) for m in all_messages)}")
    print()

    # Show message preview
    print("Conversation preview:")
    for i, msg in enumerate(all_messages[:3], 1):
        preview = msg['content'][:50] + "..." if len(msg['content']) > 50 else msg['content']
        print(f"  {i}. [{msg['role']}]: {preview}")
    if len(all_messages) > 3:
        print(f"  ... and {len(all_messages) - 3} more messages")
    print()


def simulate_compaction_logic():
    """Simulate the compaction logic."""
    print("Simulating Compaction Logic:")
    print("-" * 50)

    manager = ConversationManager()

    # Add many messages
    for i in range(20):
        manager.add_user_message(f"User message {i+1}")
        manager.add_assistant_message(f"Assistant response {i+1}")

    messages = manager.get_all_messages()
    print(f"Before compaction: {len(messages)} messages")

    # Simulate compaction - keep recent 50%
    messages_to_summarize = len(messages) // 2
    older_messages = messages[:messages_to_summarize]
    recent_messages = messages[messages_to_summarize:]

    print(f"Messages to summarize: {len(older_messages)}")
    print(f"Messages to keep: {len(recent_messages)}")
    print()

    # Show what would be summarized
    print("Messages that would be summarized:")
    for msg in older_messages[:3]:
        print(f"  - [{msg['role']}]: {msg['content']}")
    if len(older_messages) > 3:
        print(f"  ... and {len(older_messages) - 3} more")
    print()

    # Show what would be kept
    print("Recent messages to keep:")
    for msg in recent_messages[:3]:
        print(f"  - [{msg['role']}]: {msg['content']}")
    if len(recent_messages) > 3:
        print(f"  ... and {len(recent_messages) - 3} more")
    print()

    # Simulate summary
    summary = f"[Previous conversation summary]: The user and assistant discussed {messages_to_summarize // 2} topics."
    print("Generated summary:")
    print(f"  {summary}")
    print()

    # Show final state
    print(f"After compaction: 1 summary + {len(recent_messages)} recent messages")


def test_summary_prompt():
    """Test the summary prompt that would be sent to LLM."""
    print("Testing Summary Prompt:")
    print("-" * 50)

    summary_request = """Please provide a concise summary of our conversation so far. Include:
1. The main topics we discussed
2. Any important decisions or conclusions
3. Key information that should be remembered
4. Any pending tasks or questions

Keep the summary brief but comprehensive. Format it as a single message."""

    print("Summary request that would be sent:")
    print(summary_request)
    print()

    print("Example system prompt for summarization:")
    print("You are a helpful assistant that creates concise conversation summaries.")
    print()


def main():
    """Run all tests."""
    print("=" * 60)
    print("Context Compaction Test Suite")
    print("=" * 60)
    print()

    test_conversation_manager()
    simulate_compaction_logic()
    test_summary_prompt()

    print("=" * 60)
    print("Tests completed!")
    print("=" * 60)
    print()
    print("Note: Actual LLM summarization requires a running LLM server.")
    print("The full_cli app will request summaries when context usage > 75%")


if __name__ == "__main__":
    main()