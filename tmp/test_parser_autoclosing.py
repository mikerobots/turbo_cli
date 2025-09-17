#!/usr/bin/env python3
"""Test the auto-closing functionality for malformed tool calls."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import parse_response

# Test cases with unclosed tags
test_cases = [
    {
        "name": "Unclosed tool_call tag",
        "input": """Here's the directory listing:
<tool_call>
<function=run_shell_command>
<parameter=command>ls</parameter>
</function>""",
        "expected": "Should auto-close tool_call"
    },
    {
        "name": "Unclosed function tag",
        "input": """<tool_call>
<function=run_shell_command>
<parameter=command>ls</parameter>
</tool_call>""",
        "expected": "Should auto-close function"
    },
    {
        "name": "Both tags unclosed",
        "input": """Let me list the files:
<tool_call>
<function=run_shell_command>
<parameter=command>ls -la</parameter>""",
        "expected": "Should auto-close both function and tool_call"
    },
    {
        "name": "Properly closed tags",
        "input": """<tool_call>
<function=run_shell_command>
<parameter=command>pwd</parameter>
</function>
</tool_call>""",
        "expected": "Should parse without fixes"
    }
]

print("Testing Auto-Closing Functionality")
print("=" * 50)

for i, test in enumerate(test_cases, 1):
    print(f"\nTest {i}: {test['name']}")
    print(f"Expected: {test['expected']}")
    print("-" * 30)

    try:
        response = parse_response(test['input'], format_type='qwen')

        print(f"✓ Successfully parsed!")
        print(f"  Text: {response.text[:50]}..." if len(response.text) > 50 else f"  Text: {response.text}")
        print(f"  Tool calls: {len(response.tool_calls)}")

        if response.tool_calls:
            for tool_call in response.tool_calls:
                print(f"    - {tool_call.function}({tool_call.parameters})")

    except Exception as e:
        print(f"✗ Failed to parse: {e}")
        if hasattr(e, 'attempted_fixes'):
            print(f"  Attempted fixes: {e.attempted_fixes}")

print("\n" + "=" * 50)
print("Testing complete!")