#!/usr/bin/env python3
"""
Test if the /clear command is properly loaded.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.commands import create_command_manager, CommandContext
from libs.messaging import ConversationManager
from libs.session import create_session

# Create a command manager with context
conversation = ConversationManager()
session = create_session()
context = CommandContext(
    conversation=conversation,
    session=session
)

manager = create_command_manager(context)

# List all commands
print("Available commands:")
commands = manager.list_commands()
for cmd in sorted(commands):
    print(f"  /{cmd}")

print("\n" + "="*50)

# Check if clear command is registered
if "clear" in commands:
    print("✅ /clear command is registered")

    # Get help for clear command
    help_text = manager.get_help("clear")
    print("\nHelp for /clear command:")
    print(help_text)

    # Try to execute it
    print("\n" + "="*50)
    print("Testing /clear command:")
    result = manager.execute("/clear")
    print(f"Status: {result.status}")
    print(f"Message: {result.message}")
else:
    print("❌ /clear command is NOT registered!")

    # Check if basic.py module is being loaded
    from libs.commands.definitions import basic
    print("\nChecking basic.py module...")
    print(f"Module loaded: {basic}")

    # Try registering manually
    print("\nTrying to register commands manually...")
    commands_to_register = basic.register_commands()
    print(f"Commands to register: {[cmd.name for cmd in commands_to_register]}")

    for cmd in commands_to_register:
        success = manager.register_command(cmd)
        print(f"  Registering {cmd.name}: {'✅' if success else '❌'}")

    # Check again
    commands = manager.list_commands()
    print(f"\nCommands after manual registration: {sorted(commands)}")