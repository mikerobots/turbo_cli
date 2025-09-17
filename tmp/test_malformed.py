#!/usr/bin/env python3
"""Test handling of malformed tool calls."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import parse_response

# Test malformed response (no opening tag)
malformed = """<function=run_shell_command>
<parameter=command>
ls
</parameter>
</function>
</tool_call>"""

print("Testing malformed response:")
print(malformed)
print("\n" + "="*50 + "\n")

# Try with fixed version
fixed = "<tool_call>\n" + malformed
print("Fixed version:")
print(fixed)
print("\n" + "="*50 + "\n")

try:
    parsed = parse_response(fixed, format_type='qwen')
    if parsed.has_tool_calls:
        print("✓ Fixed version parsed successfully!")
        for tc in parsed.tool_calls:
            print(f"  Tool: {tc.function}")
            print(f"  Params: {tc.parameters}")
    else:
        print("No tool calls found")
except Exception as e:
    print(f"Error parsing: {e}")