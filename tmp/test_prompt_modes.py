#!/usr/bin/env python3
"""
Test prompt mode functionality.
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

print("Testing Prompt Mode System")
print("="*50)

# Check config
prompt_config = config.get("prompt_modes", {})
if prompt_config:
    print("✅ Prompt modes found in config")
    print(f"   Default mode: {prompt_config.get('default', 'chat')}")
    print(f"   Available modes: {list(prompt_config.get('modes', {}).keys())}")
else:
    print("❌ No prompt modes in config")

print("\n" + "="*50)

# List all commands
commands = command_manager.list_commands()
print(f"Available commands: {sorted(commands)}")

# Check if mode commands are registered
if "mode" in commands:
    print("✅ /mode command is registered")
else:
    print("❌ /mode command NOT registered")

if "modes" in commands:
    print("✅ /modes command is registered")
else:
    print("❌ /modes command NOT registered")

print("\n" + "="*50)

# Test /modes command
print("Testing /modes command:")
result = command_manager.execute("/modes")
print(f"Status: {result.status}")
if result.message:
    print(f"Message:\n{result.message}")

print("\n" + "="*50)

# Test /mode command (show current)
print("Testing /mode command (show current):")
result = command_manager.execute("/mode")
print(f"Status: {result.status}")

print("\n" + "="*50)

# Test switching modes
print("Testing mode switching:")
for mode in ["coding", "research", "creative"]:
    print(f"\nSwitching to {mode} mode:")
    result = command_manager.execute(f"/mode {mode}")
    print(f"  Status: {result.status}")
    if result.message:
        print(f"  Result: {result.message.split(chr(10))[0]}")  # First line only

    # Check if LLM endpoint was updated
    current_mode = command_context.get_app_state("current_prompt_mode")
    mode_info = command_context.get_app_state("prompt_mode_info")
    if mode_info:
        print(f"  Temperature: {llm_endpoint.temperature}")
        print(f"  Max tokens: {llm_endpoint.max_tokens}")

print("\n" + "="*50)
print("✅ Prompt mode system test complete!")