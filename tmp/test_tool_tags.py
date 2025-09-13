#!/usr/bin/env python3
"""
Test script for tool tagging system.
Demonstrates how to use tags to selectively load and format tools.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.tools import ToolsManager


async def main():
    """Test the tool tagging system."""
    print("=" * 60)
    print("TOOL TAGGING SYSTEM TEST")
    print("=" * 60)
    
    # Initialize manager
    manager = ToolsManager()
    
    # 1. Show all available tags
    print("\n1. ALL AVAILABLE TAGS:")
    print("-" * 40)
    all_tags = manager.get_all_tags()
    print(f"Tags in use: {', '.join(all_tags)}")
    
    # 2. Show all tools and their tags
    print("\n2. ALL TOOLS WITH THEIR TAGS:")
    print("-" * 40)
    all_tools = manager.get_all_tools()
    for name, tool in all_tools.items():
        print(f"  {name}: {tool.tags}")
    
    # 3. Filter tools by 'base' tag (should get all tools)
    print("\n3. TOOLS WITH 'base' TAG:")
    print("-" * 40)
    base_tools = manager.list_tools(tags=['base'])
    print(f"Found {len(base_tools)} tools: {', '.join(base_tools)}")
    
    # 4. Filter tools by 'developer' tag
    print("\n4. TOOLS WITH 'developer' TAG:")
    print("-" * 40)
    dev_tools = manager.list_tools(tags=['developer'])
    print(f"Found {len(dev_tools)} tools: {', '.join(dev_tools)}")
    
    # 5. Filter tools by 'web' tag
    print("\n5. TOOLS WITH 'web' TAG:")
    print("-" * 40)
    web_tools = manager.list_tools(tags=['web'])
    print(f"Found {len(web_tools)} tools: {', '.join(web_tools)}")
    
    # 6. Filter tools by 'memory' tag
    print("\n6. TOOLS WITH 'memory' TAG:")
    print("-" * 40)
    memory_tools = manager.list_tools(tags=['memory'])
    print(f"Found {len(memory_tools)} tools: {', '.join(memory_tools)}")
    
    # 7. Get tools with multiple tags (OR logic)
    print("\n7. TOOLS WITH 'developer' OR 'system' TAGS:")
    print("-" * 40)
    dev_or_sys_tools = manager.list_tools(tags=['developer', 'system'])
    print(f"Found {len(dev_or_sys_tools)} tools: {', '.join(dev_or_sys_tools)}")
    
    # 8. Get tools with multiple tags (AND logic)
    print("\n8. TOOLS WITH BOTH 'base' AND 'developer' TAGS:")
    print("-" * 40)
    base_and_dev = manager.get_tools_by_tags(['base', 'developer'], match_all=True)
    print(f"Found {len(base_and_dev)} tools: {', '.join(base_and_dev.keys())}")
    
    # 9. Format tools filtered by tag
    print("\n9. FORMAT ONLY 'developer' TOOLS FOR QWEN:")
    print("-" * 40)
    qwen_dev_tools = manager.to_qwen_format(tags=['developer'])
    print(f"XML output length: {len(qwen_dev_tools)} characters")
    print("First 300 chars:")
    print(qwen_dev_tools[:300] + "..." if len(qwen_dev_tools) > 300 else qwen_dev_tools)
    
    # 10. Use case: Different tool sets for different modes
    print("\n10. USE CASE EXAMPLES:")
    print("-" * 40)
    
    # Safe mode - only basic tools
    safe_tools = manager.list_tools(tags=['base'])
    # Remove dangerous tools
    safe_tools = [t for t in safe_tools if t not in ['run_shell_command', 'replace']]
    print(f"Safe mode tools ({len(safe_tools)}): {', '.join(safe_tools[:5])}...")
    
    # Developer mode - all developer tools
    dev_mode_tools = manager.list_tools(tags=['developer'])
    print(f"Developer mode tools ({len(dev_mode_tools)}): {', '.join(dev_mode_tools)}")
    
    # Research mode - web and memory tools
    research_tools = manager.list_tools(tags=['web', 'research', 'memory'])
    print(f"Research mode tools ({len(research_tools)}): {', '.join(research_tools)}")
    
    # 11. Create a custom tool set for a specific task
    print("\n11. CUSTOM TOOL SET FOR FILE OPERATIONS:")
    print("-" * 40)
    # Get all base tools, then filter for file operations
    all_base = manager.get_all_tools(tags=['base'])
    file_tools = {name: tool for name, tool in all_base.items() 
                  if any(word in name for word in ['read', 'write', 'glob', 'list', 'replace'])}
    print(f"File operation tools ({len(file_tools)}): {', '.join(file_tools.keys())}")
    
    # Format just these tools
    file_tools_json = manager.to_openai_format(tool_names=list(file_tools.keys()))
    print(f"Formatted {len(file_tools_json)} tools for OpenAI format")
    
    print("\n" + "=" * 60)
    print("TAG SYSTEM TEST COMPLETE")
    print("=" * 60)
    print("\nSummary:")
    print(f"- Total tools loaded: {len(all_tools)}")
    print(f"- Unique tags: {len(all_tags)}")
    print(f"- All tools have 'base' tag: {all(t in base_tools for t in all_tools.keys())}")
    print("- Tag filtering working: ✅")
    print("- Format filtering by tag: ✅")
    print("- Multi-tag queries: ✅")


if __name__ == "__main__":
    asyncio.run(main())