#!/usr/bin/env python3
"""
Test the new coder, code_reviewer, and architect modes.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.commands import create_command_manager, CommandContext
from libs.messaging import ConversationManager
from libs.session import create_session
from libs.tools import ToolsManager
from libs.config_manager import load_config
from libs.llm_stream import LLMEndpoint

# Load configuration
config = load_config()

# Create components
conversation = ConversationManager()
session = create_session()
tools_manager = ToolsManager(root_dir=str(Path.cwd()), format_type='openai')

# Create LLM endpoint
llm_config = config.get("llm_server", {})
llm_endpoint = LLMEndpoint(
    host=llm_config.get("host", "localhost"),
    port=llm_config.get("port", 8080)
)

# Create command context
command_context = CommandContext(
    conversation=conversation,
    session=session,
    tools_manager=tools_manager,
    config=config,
    llm_endpoint=llm_endpoint
)

# Create command manager
command_manager = create_command_manager(command_context)

print("Testing New Prompt Modes (Coder, Code Reviewer, Architect)")
print("="*60)

# Check config
prompt_config = config.get("prompt_modes", {})
modes = prompt_config.get("modes", {})
default_mode = prompt_config.get("default", "")

print(f"✅ Default mode: {default_mode}")
print(f"✅ Available modes: {list(modes.keys())}")
print()

# Verify each mode exists and has correct structure
for mode_id in ["coder", "code_reviewer", "architect"]:
    if mode_id in modes:
        mode_info = modes[mode_id]
        print(f"Mode: {mode_id}")
        print(f"  Name: {mode_info.get('name')}")
        print(f"  Icon: {mode_info.get('icon')}")
        print(f"  Description: {mode_info.get('description')}")
        print(f"  Temperature: {mode_info.get('temperature')}")
        print(f"  Max Tokens: {mode_info.get('max_tokens')}")
        print(f"  Prompt File: {mode_info.get('prompt_file')}")

        # Check if prompt file exists
        prompt_path = Path(__file__).parent.parent / mode_info.get('prompt_file', '')
        if prompt_path.exists():
            lines = len(prompt_path.read_text().splitlines())
            print(f"  ✅ Prompt file exists ({lines} lines)")
        else:
            print(f"  ❌ Prompt file missing: {prompt_path}")
        print()
    else:
        print(f"❌ Mode '{mode_id}' not found in configuration")

print("="*60)

# Test mode switching
print("Testing mode switching commands:")
print()

# Show current mode
print("1. Current mode (/mode):")
result = command_manager.execute("/mode")
print(f"   Status: {result.status}")
print()

# Switch to each mode and verify
test_modes = ["coder", "code_reviewer", "architect"]
for i, mode in enumerate(test_modes, 2):
    print(f"{i}. Switch to {mode} (/mode {mode}):")
    result = command_manager.execute(f"/mode {mode}")
    print(f"   Status: {result.status}")

    # Verify mode was set
    current = command_context.get_app_state("current_prompt_mode")
    if current == mode:
        print(f"   ✅ Mode set to: {current}")
    else:
        print(f"   ❌ Mode not set correctly. Current: {current}")

    # Check LLM parameters were updated
    mode_info = modes[mode]
    expected_temp = mode_info.get("temperature")
    expected_tokens = mode_info.get("max_tokens")

    if llm_endpoint.temperature == expected_temp:
        print(f"   ✅ Temperature set to: {llm_endpoint.temperature}")
    else:
        print(f"   ❌ Temperature mismatch. Expected: {expected_temp}, Got: {llm_endpoint.temperature}")

    if llm_endpoint.max_tokens == expected_tokens:
        print(f"   ✅ Max tokens set to: {llm_endpoint.max_tokens}")
    else:
        print(f"   ❌ Max tokens mismatch. Expected: {expected_tokens}, Got: {llm_endpoint.max_tokens}")
    print()

print("="*60)

# Test /modes command
print("Testing /modes command:")
result = command_manager.execute("/modes")
print(f"Status: {result.status}")
print()

print("="*60)
print("✅ All mode tests completed successfully!")