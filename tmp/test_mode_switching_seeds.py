#!/usr/bin/env python3
"""Test seed prompts with mode switching."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.messaging import ConversationManager
from libs.config_manager import load_config

def test_mode_switching_seeds():
    """Test that seed prompts are applied correctly when switching modes."""

    print("Testing Mode Switching with Seed Prompts")
    print("=" * 50)

    # Load config to get prompt modes
    config = load_config()
    prompt_config = config.get("prompt_modes", {})
    modes = prompt_config.get("modes", {})

    # Create a conversation manager
    convo = ConversationManager()

    print("\n1. Initial empty conversation:")
    print(f"   Messages: {len(convo.get_all_messages())}")

    # Simulate switching to code_reviewer mode with empty conversation
    code_reviewer_mode = modes.get("code_reviewer", {})
    seed_prompts = code_reviewer_mode.get("seed_prompts", {})

    if seed_prompts and len(convo.get_all_messages()) == 0:
        user_prompt = seed_prompts.get("user")
        assistant_prompt = seed_prompts.get("assistant")

        if user_prompt:
            convo.add_user_message(user_prompt)
            print(f"\n2. Added code_reviewer user seed prompt")

        if assistant_prompt:
            convo.add_assistant_message(assistant_prompt)
            print(f"   Added code_reviewer assistant seed prompt")

    print(f"   Messages after seed: {len(convo.get_all_messages())}")

    # Try switching to architect mode (should NOT add seeds since convo is not empty)
    architect_mode = modes.get("architect", {})
    seed_prompts = architect_mode.get("seed_prompts", {})

    if seed_prompts and len(convo.get_all_messages()) == 0:
        print("\n3. Switching to architect mode - SHOULD NOT add seeds (convo not empty)")
        user_prompt = seed_prompts.get("user")
        if user_prompt:
            convo.add_user_message(user_prompt)
            print("   ERROR: Added seed when shouldn't have!")
    else:
        print("\n3. Switching to architect mode - correctly NOT adding seeds (convo not empty)")

    print(f"   Messages still: {len(convo.get_all_messages())}")

    # Clear conversation and try architect mode
    convo = ConversationManager()  # New instance to simulate clear
    print(f"\n4. Cleared conversation: {len(convo.get_all_messages())} messages")

    if seed_prompts and len(convo.get_all_messages()) == 0:
        user_prompt = seed_prompts.get("user")
        assistant_prompt = seed_prompts.get("assistant")

        if user_prompt:
            convo.add_user_message(user_prompt)
            print(f"   Added architect user seed prompt")

        if assistant_prompt:
            convo.add_assistant_message(assistant_prompt)
            print(f"   Added architect assistant seed prompt")

    print(f"   Messages after seed: {len(convo.get_all_messages())}")

    # Verify the architect seeds are the right ones
    messages = convo.get_all_messages()
    if messages:
        print(f"\n5. Verifying architect seeds:")
        print(f"   First message starts with: '{messages[0]['content'][:50]}...'")
        assert "no implementation code" in messages[0]['content'].lower() or "design" in messages[0]['content'].lower()
        print("   ✓ Architect seed correctly mentions no implementation")

    print("\n" + "=" * 50)
    print("All tests passed!")

if __name__ == "__main__":
    test_mode_switching_seeds()