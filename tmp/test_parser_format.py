#!/usr/bin/env python3
"""
Test the parser with the exact format the LLM is returning.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import parse_response

# Test with the exact format from the LLM
test_response = """I notice you asked to run `ls` in the background, but I see the output was actually returned in the response. Let me run it properly in the background for you.

<tool_call>
<function=run_shell_command>
<parameter=command>
ls
</parameter>
<parameter=is_background>
True
</parameter>
<parameter=description>
Running ls command in background
</parameter>
</function>
</tool_call>"""

print("=" * 60)
print("TESTING PARSER WITH LLM FORMAT")
print("=" * 60)

print("\nInput response:")
print("-" * 40)
print(test_response)
print("-" * 40)

try:
    # Parse the response
    parsed = parse_response(test_response, format_type='qwen')

    print("\n✅ Parsing successful!")
    print(f"\nText portion: '{parsed.text}'")
    print(f"\nHas tool calls: {parsed.has_tool_calls}")

    if parsed.has_tool_calls:
        print(f"Number of tool calls: {len(parsed.tool_calls)}")
        for i, tc in enumerate(parsed.tool_calls):
            print(f"\nTool Call {i+1}:")
            print(f"  Function: {tc.function}")
            print(f"  Parameters: {tc.parameters}")
            print(f"  Raw: {tc.raw[:100]}...")
    else:
        print("❌ No tool calls detected!")

except Exception as e:
    print(f"\n❌ Parsing failed: {e}")
    import traceback
    traceback.print_exc()

# Test another format variation
print("\n\n" + "=" * 60)
print("TESTING WITH SIMPLER FORMAT")
print("=" * 60)

simple_response = """<tool_call>
<function=calculate>
<parameter=expression>
15 * 23
</parameter>
</function>
</tool_call>"""

print("\nInput response:")
print("-" * 40)
print(simple_response)
print("-" * 40)

try:
    parsed2 = parse_response(simple_response, format_type='qwen')

    print("\n✅ Parsing successful!")
    print(f"Has tool calls: {parsed2.has_tool_calls}")

    if parsed2.has_tool_calls:
        print(f"Number of tool calls: {len(parsed2.tool_calls)}")
        for i, tc in enumerate(parsed2.tool_calls):
            print(f"\nTool Call {i+1}:")
            print(f"  Function: {tc.function}")
            print(f"  Parameters: {tc.parameters}")
    else:
        print("❌ No tool calls detected!")

except Exception as e:
    print(f"\n❌ Parsing failed: {e}")
    import traceback
    traceback.print_exc()

# Test what simple_cli saw
print("\n\n" + "=" * 60)
print("TESTING EXACT FORMAT FROM DEBUG OUTPUT")
print("=" * 60)

debug_response = """<function=calculate>
<parameter=expression>
15 * 23
</parameter>
</function>
</tool_call>"""

print("\nInput response:")
print("-" * 40)
print(debug_response)
print("-" * 40)

try:
    # This might be missing the opening tag
    parsed3 = parse_response(debug_response, format_type='qwen')

    print("\n✅ Parsing successful!")
    print(f"Has tool calls: {parsed3.has_tool_calls}")

    if parsed3.has_tool_calls:
        print(f"Number of tool calls: {len(parsed3.tool_calls)}")
        for i, tc in enumerate(parsed3.tool_calls):
            print(f"\nTool Call {i+1}:")
            print(f"  Function: {tc.function}")
            print(f"  Parameters: {tc.parameters}")
    else:
        print("❌ No tool calls detected!")

except Exception as e:
    print(f"\n❌ Parsing failed: {e}")
    import traceback
    traceback.print_exc()