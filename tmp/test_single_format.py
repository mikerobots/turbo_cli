#!/usr/bin/env python3
"""Quick test to see raw XML format response."""

import requests

# XML format prompt
xml_prompt = """<|im_start|>system
You are a helpful AI assistant with access to tools.

## Tool Usage Instructions (XML Format)

When you need to use a tool, use this EXACT format:

<tool_call>
<function=run_shell_command>
<parameter=command>ls</parameter>
</function>
</tool_call>

Available tools:
- run_shell_command: Execute shell commands. Parameters: command (string)

IMPORTANT: You MUST use the XML format shown above for tool calls.
<|im_end|>
<|im_start|>user
Please run the ls command to list files in the current directory.
<|im_end|>
<|im_start|>assistant
"""

# Send request
response = requests.post(
    "http://localhost:8080/v1/completions",
    json={
        "prompt": xml_prompt,
        "max_tokens": 500,
        "temperature": 0.3,
        "stop": ["<|im_end|>", "<|im_start|>"],
        "stream": False
    }
)

result = response.json()
text = result.get("choices", [{}])[0].get("text", "")

print("Response:")
print(text)
print("\n" + "="*60)

if '<tool_call>' in text:
    print("✓ Contains tool_call tags")
else:
    print("✗ No tool_call tags found")