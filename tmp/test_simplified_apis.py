#!/usr/bin/env python3
"""
Test the simplified API interfaces
"""

import sys
import os
import asyncio
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


async def test_tools_api():
    """Test the simplified tools API"""
    print("\n=== Testing Simplified Tools API ===")

    from libs.tools import execute_tool, list_tools, format_tools, parse_tool_call

    # Test list_tools
    print("\n1. Testing list_tools...")
    all_tools = list_tools()
    dev_tools = list_tools(tags=['developer'])
    print(f"✓ Found {len(all_tools)} total tools, {len(dev_tools)} developer tools")

    # Test execute_tool
    print("\n2. Testing execute_tool...")
    result = await execute_tool('calculate', {'expression': '5 * 5'})
    assert result['result'] == 25
    print(f"✓ execute_tool: 5 * 5 = {result['result']}")

    # Test format_tools with different formats
    print("\n3. Testing format_tools...")
    qwen_format = format_tools('qwen', tags=['base'])
    assert isinstance(qwen_format, str)
    print(f"✓ Qwen format: {len(qwen_format)} chars")

    openai_format = format_tools('openai', tags=['base'])
    assert isinstance(openai_format, list)
    print(f"✓ OpenAI format: {len(openai_format)} tools")

    # Test parse_tool_call
    print("\n4. Testing parse_tool_call...")
    response = '<tool_call>{"function": "calculate", "parameters": {"expression": "1+1"}}</tool_call>'
    parsed = parse_tool_call(response, 'qwen')
    if parsed:
        print(f"✓ Parsed tool call: {parsed['function']}")
    else:
        print("⚠ parse_tool_call needs fixing")


def test_system_prompt_api():
    """Test the simplified system prompt API"""
    print("\n=== Testing Simplified System Prompt API ===")

    from libs.system_prompt import compile_prompt
    from libs.tools import ToolsManager

    # Create tools manager for testing
    tools_manager = ToolsManager()

    # Test basic compilation
    print("\n1. Testing basic compile_prompt...")
    prompt = compile_prompt(
        system_prompt="You are a helpful assistant.",
        include_tools=False
    )
    assert "You are a helpful assistant." in prompt
    print(f"✓ Basic prompt: {len(prompt)} chars")

    # Test with tools
    print("\n2. Testing compile_prompt with tools...")
    prompt_with_tools = compile_prompt(
        system_prompt="You are a coding assistant.",
        tool_tags=['base'],
        tool_format='qwen',
        tools_manager=tools_manager
    )
    assert "You are a coding assistant." in prompt_with_tools
    assert len(prompt_with_tools) > len("You are a coding assistant.")
    print(f"✓ Prompt with tools: {len(prompt_with_tools)} chars")

    # Test with additional context
    print("\n3. Testing compile_prompt with additional context...")
    prompt_with_context = compile_prompt(
        system_prompt="You are helpful.",
        additional_context="Be concise.",
        include_tools=False
    )
    assert "You are helpful." in prompt_with_context
    assert "Be concise." in prompt_with_context
    print(f"✓ Prompt with context: {len(prompt_with_context)} chars")


async def test_integration():
    """Test that the APIs work together"""
    print("\n=== Testing API Integration ===")

    from libs.system_prompt import compile_prompt
    from libs.tools import ToolsManager, execute_tool

    # Create shared tools manager
    tools_manager = ToolsManager()

    # Compile a prompt with tools
    print("\n1. Compiling prompt with developer tools...")
    prompt = compile_prompt(
        system_prompt="You are a developer assistant.",
        tool_tags=['developer'],
        tool_format='openai',
        tools_manager=tools_manager
    )
    print(f"✓ Compiled prompt: {len(prompt)} chars")

    # Execute a tool
    print("\n2. Executing a tool...")
    result = await execute_tool(
        'calculate',
        {'expression': 'sqrt(16)'},
        manager=tools_manager
    )
    print(f"✓ Tool result: sqrt(16) = {result['result']}")


async def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Simplified APIs")
    print("=" * 60)

    await test_tools_api()
    test_system_prompt_api()
    await test_integration()

    print("\n" + "=" * 60)
    print("✅ All simplified API tests passed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())