#!/usr/bin/env python3
"""Test the repetition filter."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.messaging.filters.repetition_filter import check_for_repetition, filter_repetition

# Test cases
test_cases = [
    # Normal text - should pass
    ("This is a normal response with no repetition.", False),

    # Character repetition
    ("This is fine but then " + "=" * 100 + " too many equals", True),

    # Phrase repetition
    ("The result is 42. " * 10, True),

    # Line repetition (like "I see the same listing")
    ("I see the same listing as before:\nfile1.txt\nfile2.txt\n" * 6, True),

    # Subtle repetition pattern
    ("run ls again\nrun ls again\nrun ls again\nrun ls again\nrun ls again\nrun ls again", True),

    # Real example from logs
    ("""I see the same listing as before:

app
app_design.md
base
bin
CLAUDE.md

I see the same listing as before:

app
app_design.md
base
bin
CLAUDE.md

I see the same listing as before:

app
app_design.md
base
bin
CLAUDE.md""", True),
]

print("Testing Repetition Filter")
print("=" * 50)

for i, (text, should_detect) in enumerate(test_cases):
    has_repetition, description = check_for_repetition(text)

    # Show shortened version of text
    display_text = text[:50] + "..." if len(text) > 50 else text
    display_text = display_text.replace('\n', '\\n')

    print(f"\nTest {i+1}: {display_text}")
    print(f"  Expected: {'Repetition' if should_detect else 'No repetition'}")
    print(f"  Detected: {'Repetition' if has_repetition else 'No repetition'}")

    if has_repetition:
        print(f"  Description: {description}")

    if has_repetition == should_detect:
        print("  ✓ PASSED")
    else:
        print("  ✗ FAILED")

# Test the filter function
print("\n" + "=" * 50)
print("Testing message filtering:")

message = {
    'role': 'assistant',
    'content': "The answer is " + "42 " * 100
}

filtered = filter_repetition(message)
print(f"\nOriginal length: {len(message['content'])}")
print(f"Filtered length: {len(filtered['content'])}")
if 'repetition_detected' in filtered:
    print(f"Repetition detected: {filtered['repetition_description']}")
    print(f"Filtered content ends with: ...{filtered['content'][-100:]}")