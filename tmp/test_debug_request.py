#!/usr/bin/env python3
"""
Debug script to test what's being sent to the LLM server
"""

import sys
import json
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from libs.tools.api import ToolsManager
from libs.system_prompt.api import compile_prompt
from base.config import Config

# Initialize
config = Config()
tools_manager = ToolsManager(format_type='qwen')

# Compile system prompt with tools
system_prompt = compile_prompt(
    system_prompt_file="system_prompt.md",
    tool_tags=['base'],
    include_tools=True,
    tool_format='qwen',
    tools_manager=tools_manager,
    prompts_dir=Path(__file__).parent.parent / "prompts"
)

# Print info about the prompt
print(f"System prompt length: {len(system_prompt)} characters")
print(f"System prompt first 500 chars:")
print("=" * 50)
print(system_prompt[:500])
print("=" * 50)
print(f"\nSystem prompt last 500 chars:")
print("=" * 50)
print(system_prompt[-500:])
print("=" * 50)

# Build test request
llm_config = config.get('llm_server', {})
data = {
    "messages": [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": "What is 2+2?"
        }
    ],
    "model": llm_config.get('model'),
    "temperature": 0.7,
    "max_tokens": 50,
    "stream": False
}

# Write request to file for inspection
with open('/tmp/test_request.json', 'w') as f:
    json.dump(data, f, indent=2)

print(f"\nRequest written to /tmp/test_request.json")
print(f"Request size: {len(json.dumps(data))} bytes")

# Test with minimal system prompt
minimal_data = {
    "messages": [
        {
            "role": "system",
            "content": "You are a helpful assistant."
        },
        {
            "role": "user",
            "content": "What is 2+2?"
        }
    ],
    "model": llm_config.get('model'),
    "temperature": 0.7,
    "max_tokens": 50,
    "stream": False
}

print("\nTesting with minimal prompt...")
import requests
response = requests.post('http://localhost:8080/v1/chat/completions', json=minimal_data)
print(f"Minimal request status: {response.status_code}")
if response.status_code == 200:
    print("Response:", response.json()['choices'][0]['message']['content'][:100])

print("\nTesting with full system prompt...")
response = requests.post('http://localhost:8080/v1/chat/completions', json=data)
print(f"Full request status: {response.status_code}")
if response.status_code == 200:
    print("Response:", response.json()['choices'][0]['message']['content'][:100])
else:
    print("Error:", response.text[:500])