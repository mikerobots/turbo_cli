#!/usr/bin/env python3
"""
Test what the compiled system prompt looks like.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.system_prompt import compile_prompt
from libs.tools import ToolsManager

# Initialize tools manager
project_root = Path(__file__).parent.parent
tools_manager = ToolsManager(
    root_dir=str(project_root),
    format_type='qwen'
)

# Get base system prompt
prompt_file = project_root / "prompts" / "system_prompt.md"

# Compile with tool definitions
compiled = compile_prompt(
    system_prompt_file=str(prompt_file),
    include_tools=True,
    tool_format='qwen',
    tools_manager=tools_manager
)

print("=" * 60)
print("COMPILED SYSTEM PROMPT")
print("=" * 60)
print(compiled[:2000])  # First 2000 chars
print("\n... [truncated] ...\n")
print(compiled[-500:])  # Last 500 chars