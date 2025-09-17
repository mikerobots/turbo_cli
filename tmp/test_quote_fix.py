#!/usr/bin/env python3
"""Debug quote fixing."""

import re

text = """<tool_call>
{'function': 'calculate', 'parameters': {'expression': '5 * 5'}}
</tool_call>"""

print("Original:")
print(text)

# Extract content between tool_call tags
pattern = r'<tool_call>(.*?)</tool_call>'
matches = re.findall(pattern, text, re.DOTALL)

print(f"\nFound {len(matches)} matches")

for content in matches:
    content = content.strip()
    print(f"\nContent: {repr(content)}")
    print(f"Starts with '{{'?: {content.startswith('{')}")
    has_quotes = "'" in content
    print(f"Has single quotes?: {has_quotes}")

    if content.startswith('{') and "'" in content:
        fixed_content = content

        # Replace 'key': patterns
        print("\nStep 1: Replace 'key': patterns")
        fixed_content = re.sub(r"'([^']+)'(\s*):", r'"\1"\2:', fixed_content)
        print(f"After step 1: {fixed_content}")

        # Replace : 'value' patterns
        print("\nStep 2: Replace : 'value' patterns")
        fixed_content = re.sub(r":\s*'([^']*)'", r': "\1"', fixed_content)
        print(f"After step 2: {fixed_content}")

        # Check if it's valid JSON now
        import json
        try:
            parsed = json.loads(fixed_content)
            print(f"\n✓ Valid JSON! Parsed: {parsed}")
        except json.JSONDecodeError as e:
            print(f"\n✗ Still not valid JSON: {e}")