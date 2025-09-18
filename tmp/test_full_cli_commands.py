#!/usr/bin/env python3
"""
Test command handling in full_cli.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import the FullCLI components
from app.cli_config import AppConfig
from libs.commands import create_command_manager, CommandContext
from libs.messaging import ConversationManager
from libs.session import create_session
from libs.tools import ToolsManager

# Create components like FullCLI does
app_config = AppConfig()
conversation = ConversationManager()
session = create_session()
tools_manager = ToolsManager(root_dir=str(Path.cwd()), format_type='openai')

# Create command context
command_context = CommandContext(
    conversation=conversation,
    session=session,
    tools_manager=tools_manager
)
command_context.working_directory = str(Path.cwd())

# Create command manager like FullCLI does
command_manager = create_command_manager(command_context)

print("Testing command system like FullCLI...")
print("="*50)

# List available commands
commands = command_manager.list_commands()
print(f"Available commands: {sorted(commands)}")
print()

# Test execute_command method (like full_cli.py does)
print("Testing execute_command method:")
command = "clear"
args = []

try:
    result = command_manager.execute_command(command, args, command_context)
    print(f"  Command: {command}")
    print(f"  Status: {result.status}")
    print(f"  Message: {result.message}")
except Exception as e:
    print(f"  Error executing command: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*50)

# Test with execute method (full command line)
print("Testing execute method (with slash):")
try:
    result = command_manager.execute("/clear")
    print(f"  Status: {result.status}")
    print(f"  Message: {result.message}")
except Exception as e:
    print(f"  Error: {e}")

print("\n" + "="*50)

# Check if there's an issue with command registration
print("Checking command registration:")
cmd = command_manager.registry.get("clear")
if cmd:
    print(f"  ✅ 'clear' command found in registry")
    print(f"     Name: {cmd.name}")
    print(f"     Description: {cmd.description}")
    print(f"     Aliases: {cmd.aliases}")
else:
    print(f"  ❌ 'clear' command NOT found in registry")

# Check all registered commands
print("\nAll registered commands in registry:")
for name in sorted(command_manager.registry.commands.keys()):
    print(f"  - {name}")