#!/usr/bin/env python3
"""
Demo script showing tool validators in action.

This demonstrates how the system blocks dangerous commands
while allowing safe operations.
"""

import sys
import asyncio
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from libs.tools import ToolsManager
from libs.response_validator import ResponseValidator, ValidationLevel
from libs.common_types import Response, ToolCall


async def main():
    """Demo the tool validation system"""

    # Get the current working directory as root
    root_dir = str(Path.cwd())
    print(f"Using root directory: {root_dir}\n")

    # Create ToolsManager with root directory restriction
    manager = ToolsManager(root_dir=root_dir)

    # Create ResponseValidator
    validator = ResponseValidator(manager, level=ValidationLevel.NORMAL)

    print("=" * 60)
    print("TOOL VALIDATOR DEMO")
    print("=" * 60)

    # Test cases to demonstrate
    test_cases = [
        {
            "name": "Blocked: Change Directory (cd)",
            "tool": "run_shell_command",
            "params": {"command": "cd /tmp"}
        },
        {
            "name": "Blocked: Remove with relative path",
            "tool": "run_shell_command",
            "params": {"command": "rm file.txt"}
        },
        {
            "name": "Blocked: Remove outside root directory",
            "tool": "run_shell_command",
            "params": {"command": "rm -rf /etc/passwd"}
        },
        {
            "name": "Allowed: List files",
            "tool": "run_shell_command",
            "params": {"command": "ls -la"}
        },
        {
            "name": "Allowed: Print working directory",
            "tool": "run_shell_command",
            "params": {"command": "pwd"}
        },
        {
            "name": "Allowed: Echo command",
            "tool": "run_shell_command",
            "params": {"command": "echo 'Hello World'"}
        },
        {
            "name": "Blocked: Access sensitive file",
            "tool": "write_file",
            "params": {"file_path": "/home/user/.ssh/id_rsa", "content": "test"}
        },
        {
            "name": "Allowed: Write to file in current directory",
            "tool": "write_file",
            "params": {"file_path": f"{root_dir}/tmp/test.txt", "content": "test"}
        }
    ]

    for test in test_cases:
        print(f"\n{test['name']}")
        print("-" * 40)

        # Check if tool exists
        if test['tool'] not in manager.tools:
            print(f"Tool '{test['tool']}' not found - skipping")
            continue

        # Create a response with this tool call
        response = Response(
            text="Testing",
            tool_calls=[
                ToolCall(
                    function=test['tool'],
                    parameters=test['params']
                )
            ]
        )

        # Validate the response
        result = validator.validate(response)

        if result.is_valid:
            print("✅ ALLOWED")
            print(f"   Command: {test['params']}")
        else:
            print("❌ BLOCKED")
            print(f"   Command: {test['params']}")
            print(f"   Reason: {result.errors[0].message}")

    print("\n" + "=" * 60)
    print("VALIDATOR STATISTICS")
    print("=" * 60)

    # Show which tools have validators
    tools_with_validators = [
        name for name in manager.tools.keys()
        if name in manager.tool_validators
    ]

    print(f"Tools with validators: {len(tools_with_validators)}")
    for tool_name in tools_with_validators:
        validator_obj = manager.tool_validators[tool_name]
        validator_type = type(validator_obj).__name__
        print(f"  - {tool_name}: {validator_type}")

    print("\n" + "=" * 60)
    print("DEMO COMPLETE")
    print("=" * 60)
    print("\nThe validator system successfully:")
    print("  ✓ Blocks dangerous commands (cd, rm without absolute path)")
    print("  ✓ Restricts file operations to the root directory")
    print("  ✓ Prevents access to sensitive files")
    print("  ✓ Allows safe operations to proceed")


if __name__ == "__main__":
    asyncio.run(main())