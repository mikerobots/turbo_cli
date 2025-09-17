#!/usr/bin/env python3
"""Debug parser fixing."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser.parsers.qwen_parser import QwenParser

test_response = """<tool_call>
{'function': 'calculate', 'parameters': {'expression': '5 * 5'}}
</tool_call>"""

print("Testing response:")
print(test_response)
print("\n" + "="*50)

parser = QwenParser()

# Test the fix directly
print("Testing _fix_single_quotes directly:")
fixed = parser._fix_single_quotes(test_response)
print(f"Fixed: {fixed}")
print(f"Changed?: {fixed != test_response}")

# Now test the attempt method
print("\n" + "="*50)
print("Testing _attempt_tool_extraction:")
tool_calls, final_response = parser._attempt_tool_extraction(test_response)
print(f"Tool calls: {tool_calls}")
print(f"Attempted fixes: {parser._get_attempted_fixes()}")

if tool_calls:
    for tc in tool_calls:
        print(f"  - Function: {tc.function}")
        print(f"    Parameters: {tc.parameters}")