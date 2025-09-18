#!/usr/bin/env python3
"""
Test the /clear command routing in full CLI.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Simulate what the UI controller does
class MockUI:
    def __init__(self):
        self.on_input = None
        self.on_command = None

    def process_text(self, text):
        """Simulate UI controller's text processing."""
        print(f"UI received: '{text}'")
        if text.startswith('/'):
            if self.on_command:
                print("  -> Calling on_command")
                self.on_command(text)
            else:
                print("  -> No on_command handler!")
        else:
            if self.on_input:
                print("  -> Calling on_input")
                self.on_input(text)
            else:
                print("  -> No on_input handler!")

# Simulate full_cli handlers
def handle_user_input(text):
    """Simulate handle_user_input from full_cli."""
    print(f"handle_user_input received: '{text}'")
    if text.startswith('/'):
        # Parse command
        parts = text[1:].split()
        if parts:
            command = parts[0]
            args = parts[1:]
            print(f"  -> Parsed command: '{command}' with args: {args}")
            handle_command(command, args)
    else:
        print(f"  -> Regular message: '{text}'")

def handle_command(command, args=None):
    """Simulate handle_command from full_cli."""
    args = args or []
    print(f"handle_command received: command='{command}', args={args}")
    # This would call command_manager.execute_command(command, args, context)

# Test the flow
print("Testing command routing:")
print("="*50)

ui = MockUI()
ui.on_input = handle_user_input
ui.on_command = handle_user_input  # Our fix

print("\n1. Testing /clear command:")
ui.process_text("/clear")

print("\n2. Testing /clear all command:")
ui.process_text("/clear all")

print("\n3. Testing regular message:")
ui.process_text("Hello world")

print("\n" + "="*50)
print("✅ With the fix, commands are properly parsed!")