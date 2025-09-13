#!/usr/bin/env python3
"""
Update imports in tool definition files to use the new base location
"""

import os
import re
from pathlib import Path

def update_imports_in_file(file_path):
    """Update imports in a single file"""
    with open(file_path, 'r') as f:
        content = f.read()

    # Replace the old import with the new one
    old_import = "from tools.base_tool import Tool, Parameter"
    new_import = "from tools.base import Tool, Parameter"

    if old_import in content:
        content = content.replace(old_import, new_import)
        with open(file_path, 'w') as f:
            f.write(content)
        print(f"✓ Updated: {file_path.name}")
        return True
    return False

def main():
    # Get the tools/definitions directory
    definitions_dir = Path(__file__).parent.parent / 'tools' / 'definitions'

    if not definitions_dir.exists():
        print(f"Directory not found: {definitions_dir}")
        return

    # Find all Python files
    py_files = list(definitions_dir.glob('*.py'))

    print(f"Found {len(py_files)} Python files in {definitions_dir}")
    print("-" * 40)

    updated_count = 0
    for file_path in py_files:
        if update_imports_in_file(file_path):
            updated_count += 1

    print("-" * 40)
    print(f"Updated {updated_count} files")

if __name__ == "__main__":
    main()