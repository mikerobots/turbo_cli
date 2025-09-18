#!/usr/bin/env python3
"""Test the seed prompts functionality."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.messaging import ConversationManager

def test_seed_prompts():
    """Test that seed prompts work correctly."""

    print("Testing Seed Prompts Functionality")
    print("=" * 50)

    # Load config
    config_path = Path(__file__).parent.parent / "config.json"
    with open(config_path) as f:
        config = json.load(f)

    prompt_modes = config.get("prompt_modes", {}).get("modes", {})

    # Test each mode's seed prompts
    for mode_name, mode_info in prompt_modes.items():
        print(f"\nMode: {mode_name}")
        print("-" * 30)

        seed_prompts = mode_info.get("seed_prompts", {})
        user_prompt = seed_prompts.get("user")
        assistant_prompt = seed_prompts.get("assistant")

        print(f"  User seed: {user_prompt}")
        print(f"  Assistant seed: {assistant_prompt}")

        if user_prompt or assistant_prompt:
            # Create a conversation manager
            convo = ConversationManager()

            # Add seed prompts
            if user_prompt:
                convo.add_user_message(user_prompt)
                print(f"  ✓ Added user seed prompt")

            if assistant_prompt:
                convo.add_assistant_message(assistant_prompt)
                print(f"  ✓ Added assistant seed prompt")

            # Check the messages
            messages = convo.get_all_messages()
            print(f"  Total messages in conversation: {len(messages)}")

            for msg in messages:
                role = msg.get("role", "")
                content = msg.get("content", "")[:50] + "..."
                print(f"    - {role}: {content}")
        else:
            print(f"  No seed prompts configured")

    print("\n" + "=" * 50)
    print("Test completed successfully!")

if __name__ == "__main__":
    test_seed_prompts()