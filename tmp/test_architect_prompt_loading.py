#!/usr/bin/env python3
"""
Test that the architect prompt is being loaded correctly.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.config_manager import load_config
from libs.commands import create_command_manager, CommandContext
from libs.messaging import ConversationManager
from libs.session import create_session
from libs.tools import ToolsManager
from libs.llm_stream import LLMEndpoint

# Load configuration
config = load_config()

# Get prompt modes
prompt_modes = config.get("prompt_modes", {})
modes = prompt_modes.get("modes", {})

print("Testing Architect Prompt Loading")
print("="*60)

# Check architect mode in config
if "architect" in modes:
    architect_info = modes["architect"]
    print(f"✅ Architect mode found in config")
    print(f"   Prompt file: {architect_info.get('prompt_file')}")

    # Load the actual prompt file
    prompt_file = Path(__file__).parent.parent / architect_info.get('prompt_file')
    if prompt_file.exists():
        content = prompt_file.read_text()
        lines = content.splitlines()

        # Check for key architect-specific content
        print(f"\n✅ Architect prompt file exists ({len(lines)} lines)")

        # Look for critical rules
        critical_lines = [
            line for line in lines
            if "NEVER WRITE CODE" in line or
               "DESIGN FOR LLMs" in line or
               "ONE FILE RULE" in line
        ]

        print(f"\nCritical architect rules found:")
        for line in critical_lines[:5]:
            print(f"  - {line.strip()}")

        # Check first few lines
        print(f"\nFirst 10 lines of architect prompt:")
        for i, line in enumerate(lines[:10], 1):
            print(f"  {i:2}: {line}")

    else:
        print(f"❌ Architect prompt file NOT found at: {prompt_file}")
else:
    print(f"❌ Architect mode NOT in config")

print("\n" + "="*60)

# Now test actual mode switching and prompt compilation
from app.full_cli import FullCLI

class MockStdscr:
    def __init__(self):
        pass

# Try to test prompt compilation
print("Testing prompt compilation for architect mode:")
try:
    # Create minimal config for FullCLI
    test_config = load_config()

    # Check what _compile_system_prompt would load for architect
    prompt_modes = test_config.get("prompt_modes", {}).get("modes", {})
    architect_info = prompt_modes.get("architect", {})
    prompt_file_path = architect_info.get("prompt_file", "prompts/system_prompt.md")

    prompt_file = Path(__file__).parent.parent / prompt_file_path

    print(f"Full path being used: {prompt_file}")
    print(f"Path exists: {prompt_file.exists()}")

    if prompt_file.exists():
        # Read first 500 chars
        with open(prompt_file, 'r') as f:
            content = f.read(500)
        print(f"\nFirst 500 chars of loaded prompt:")
        print(content)
        print("...")

except Exception as e:
    print(f"Error testing prompt compilation: {e}")

print("\n" + "="*60)

# Test with command manager
print("Testing mode switch with command manager:")

conversation = ConversationManager()
session = create_session()
tools_manager = ToolsManager(root_dir=str(Path.cwd()), format_type='openai')
llm_endpoint = LLMEndpoint(host="localhost", port=8080)

command_context = CommandContext(
    conversation=conversation,
    session=session,
    tools_manager=tools_manager,
    config=config,
    llm_endpoint=llm_endpoint
)

command_manager = create_command_manager(command_context)

# Switch to architect mode
result = command_manager.execute("/mode architect")
print(f"Mode switch result: {result.status}")

# Check if mode was set
current_mode = command_context.get_app_state("current_prompt_mode")
print(f"Current mode after switch: {current_mode}")

if current_mode == "architect":
    print("✅ Mode successfully switched to architect")
else:
    print(f"❌ Mode is {current_mode}, not architect")

print("\n" + "="*60)
print("Architect prompt loading test complete")