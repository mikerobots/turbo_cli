#!/usr/bin/env python3
"""Test that parser automatically fixes malformed tool calls."""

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

print("Testing malformed response with parser:")
print(malformed)
print("\n" + "="*50 + "\n")

try:
    # Parser should automatically fix this
    parsed = parse_response(malformed, format_type='qwen')
    if parsed.has_tool_calls:
        print("✓ Parser automatically fixed and parsed the malformed tool call!")
        for tc in parsed.tool_calls:
            print(f"  Tool: {tc.function}")
            print(f"  Params: {tc.parameters}")
    else:
        print("❌ No tool calls found")
except Exception as e:
    print(f"❌ Error parsing: {e}")