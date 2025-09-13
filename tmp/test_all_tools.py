#!/usr/bin/env python3
"""
Test script to verify all tools from system_prompt.md are implemented.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.tools import ToolsManager


async def main():
    """Test all tools are loaded."""
    print("=" * 60)
    print("CHECKING ALL TOOLS FROM SYSTEM_PROMPT.MD")
    print("=" * 60)
    
    # Expected tools from system_prompt.md
    expected_tools = [
        'list_directory',
        'read_file',
        'search_file_content',
        'glob',
        'replace',
        'write_file',
        'web_fetch',
        'read_many_files',
        'run_shell_command',
        'save_memory',
        'todo_write',
        'calculate'  # Extra tool we added
    ]
    
    # Load tools
    manager = ToolsManager()
    loaded_tools = manager.list_tools()
    
    print(f"\nExpected tools: {len(expected_tools)}")
    print(f"Loaded tools: {len(loaded_tools)}")
    print()
    
    # Check each expected tool
    missing = []
    found = []
    
    for tool_name in expected_tools:
        if tool_name in loaded_tools:
            tool = manager.get_tool(tool_name)
            print(f"✅ {tool_name}: {tool.get_description()[:60]}...")
            found.append(tool_name)
        else:
            print(f"❌ {tool_name}: MISSING")
            missing.append(tool_name)
    
    # Check for extra tools
    extra = []
    for tool_name in loaded_tools:
        if tool_name not in expected_tools:
            extra.append(tool_name)
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Found: {len(found)}/{len(expected_tools)} tools")
    
    if missing:
        print(f"\n⚠️  Missing tools: {', '.join(missing)}")
    else:
        print("\n✅ All expected tools are implemented!")
    
    if extra:
        print(f"\n📦 Extra tools (not in system_prompt.md): {', '.join(extra)}")
    
    # Test a quick execution of each tool
    print("\n" + "=" * 60)
    print("TESTING TOOL EXECUTION")
    print("=" * 60)
    
    test_results = {}
    
    # Test each loaded tool with minimal parameters
    for tool_name in loaded_tools:
        tool = manager.get_tool(tool_name)
        
        # Get a simple test case for each tool
        test_params = get_test_params(tool_name)
        
        try:
            result = await manager.execute_tool(tool_name, test_params)
            if 'error' in result:
                test_results[tool_name] = f"⚠️  Error: {result['error'][:50]}"
            else:
                test_results[tool_name] = "✅ Success"
        except Exception as e:
            test_results[tool_name] = f"❌ Exception: {str(e)[:50]}"
    
    for tool_name, result in test_results.items():
        print(f"{tool_name}: {result}")
    
    # Test Qwen format generation
    print("\n" + "=" * 60)
    print("TESTING QWEN FORMAT GENERATION")
    print("=" * 60)
    
    qwen_output = manager.to_qwen_format(['read_file', 'calculate'])
    print("Sample Qwen XML format generated:")
    print(qwen_output[:300] + "..." if len(qwen_output) > 300 else qwen_output)
    
    print("\n✅ All tests complete!")


def get_test_params(tool_name: str) -> dict:
    """Get minimal test parameters for each tool."""
    test_params = {
        'list_directory': {'path': '/home/mike/cli'},
        'read_file': {'file_path': '/home/mike/cli/README.md', 'limit': 1},
        'search_file_content': {'pattern': 'def', 'path': '/home/mike/cli', 'maxResults': 1},
        'glob': {'pattern': '*.py', 'path': '/home/mike/cli'},
        'replace': {'file_path': '/tmp/test.txt', 'old_string': 'test', 'new_string': 'test'},
        'write_file': {'file_path': '/tmp/test_write.txt', 'content': 'test'},
        'web_fetch': {'url': 'https://example.com', 'prompt': 'summarize'},
        'read_many_files': {'paths': ['*.md']},
        'run_shell_command': {'command': 'echo test'},
        'save_memory': {'fact': 'Test fact', 'scope': 'project'},
        'todo_write': {'todos': [{'content': 'Test todo', 'status': 'pending', 'id': 'test1'}]},
        'calculate': {'expression': '2+2'}
    }
    return test_params.get(tool_name, {})


if __name__ == "__main__":
    # Check if aiohttp is installed for web_fetch
    try:
        import aiohttp
    except ImportError:
        print("Note: aiohttp not installed. Installing for web_fetch tool...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "aiohttp"])
    
    asyncio.run(main())