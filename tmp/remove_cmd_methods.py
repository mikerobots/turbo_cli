#!/usr/bin/env python3
"""
Script to remove old cmd_* methods from full_cli.py
"""

import re

# Read the file
with open('/home/mike/cli/app/full_cli.py', 'r') as f:
    content = f.read()

# Find all cmd_ method definitions and their content
# Pattern to match from "def cmd_" to the next "def " or "async def "
pattern = r'    def cmd_\w+\(self[^)]*\):.*?(?=\n    (?:def |async def )|$)'

# Remove all cmd_ methods
new_content = re.sub(pattern, '', content, flags=re.DOTALL)

# Clean up any multiple blank lines left behind
new_content = re.sub(r'\n\n\n+', '\n\n', new_content)

# Write back
with open('/home/mike/cli/app/full_cli.py', 'w') as f:
    f.write(new_content)

print("Removed all cmd_* methods from full_cli.py")

# Count how many methods were removed
matches = re.findall(r'def cmd_(\w+)', content)
print(f"Removed {len(matches)} methods: {', '.join(matches)}")