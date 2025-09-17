#!/usr/bin/env python3
"""Debug single quotes JSON parsing issue."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import parse_response

# Test case from the test suite
test_response = """<tool_call>
{'function': 'calculate', 'parameters': {'expression': '5 * 5'}}
</tool_call>"""

print("Testing response:")
print(test_response)
print("\n" + "="*50)

try:
    result = parse_response(test_response, 'qwen')
    print("✓ Parsing successful!")
    print(f"Has tool calls: {result.has_tool_calls}")
    if result.tool_calls:
        for tc in result.tool_calls:
            print(f"  - Function: {tc.function}")
            print(f"    Parameters: {tc.parameters}")
except Exception as e:
    print(f"✗ Parsing failed: {e}")
    print(f"Error type: {type(e).__name__}")

    # Try to see what the parser is doing
    from libs.response_parser.parsers.qwen_parser import QwenParser
    parser = QwenParser()

    # Check if it detects the tool
    print(f"\nDetects tool: {parser.is_tool_response(test_response)}")

    # Try the fix_single_quotes method directly
    print("\nTrying to fix single quotes...")
    fixed = parser._fix_single_quotes(test_response)
    print("Fixed version:")
    print(fixed)

    # Try parsing the fixed version
    try:
        result = parse_response(fixed, 'qwen')
        print("\n✓ Fixed version parses successfully!")
        if result.tool_calls:
            for tc in result.tool_calls:
                print(f"  - Function: {tc.function}")
                print(f"    Parameters: {tc.parameters}")
    except Exception as e2:
        print(f"\n✗ Fixed version still fails: {e2}")