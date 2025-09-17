#!/usr/bin/env python3
"""Debug regex matching."""

import re

text = """<tool_call>
{'function': 'calculate', 'parameters': {'expression': '5 * 5'}}
</tool_call>"""

print("Original text:")
print(text)

# Test the regex pattern
pattern = r'<tool_call>(.*?)</tool_call>'
matches = re.findall(pattern, text, re.DOTALL)

print(f"\nPattern: {pattern}")
print(f"Matches found: {len(matches)}")

if matches:
    for i, match in enumerate(matches):
        print(f"\nMatch {i}:")
        print(f"  Raw: {repr(match)}")
        print(f"  Stripped: {repr(match.strip())}")
        print(f"  Starts with '{{': {match.strip().startswith('{')}")

# Now let's see if the condition in _fix_single_quotes is met
print("\n" + "="*50)
print("Checking conditions:")
print(f"'<tool_call>' in text: {'<tool_call>' in text}")
has_quotes = "'" in text
print(f"\"'\" in text: {has_quotes}")

if '<tool_call>' in text and "'" in text:
    print("\nConditions met! Processing...")
    matches = re.findall(pattern, text, re.DOTALL)
    for content in matches:
        content = content.strip()
        print(f"Content: {repr(content)}")
        print(f"Starts with '{{': {content.startswith('{')}")
        has_content_quotes = "'" in content
        print(f"Has single quotes: {has_content_quotes}")

        if content.startswith('{') and "'" in content:
            print("\nWould process this content!")
            # Test the replacement patterns
            fixed = content
            fixed = re.sub(r"'([^']+)'(\s*):", r'"\1"\2:', fixed)
            print(f"After pattern 1: {fixed}")
            fixed = re.sub(r":\s*'([^']*)'", r': "\1"', fixed)
            print(f"After pattern 2: {fixed}")