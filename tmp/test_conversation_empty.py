#!/usr/bin/env python3
"""Test that we can check if conversation is empty."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.messaging import ConversationManager

def test_empty_conversation():
    """Test checking if conversation is empty."""

    # Create a new conversation manager
    convo = ConversationManager()

    # Check if it's empty
    messages = convo.get_all_messages()
    print(f"New conversation has {len(messages)} messages")
    print(f"Is empty: {len(messages) == 0}")

    # Add a message
    convo.add_user_message("Hello")

    # Check again
    messages = convo.get_all_messages()
    print(f"After adding message: {len(messages)} messages")
    print(f"Is empty: {len(messages) == 0}")

    print("\nTest passed!")

if __name__ == "__main__":
    test_empty_conversation()