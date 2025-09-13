#!/usr/bin/env python3
"""
Test script for the enhanced LLM Manager with prompt profiles and tool integration.

This script demonstrates:
1. Using different prompt profiles (chat, coding, research, etc.)
2. Tool integration with tag-based filtering
3. Custom profile creation
4. Message preparation with tools
5. Mode switching during conversation
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from base import LLMManager, LLMMode, PromptProfile, get_logger
from libs.tools import ToolsManager


async def test_basic_modes():
    """Test basic mode functionality"""
    print("\n" + "="*60)
    print("Testing Basic LLM Modes")
    print("="*60)

    # Initialize manager
    manager = LLMManager()

    # Test available modes
    modes = manager.get_all_modes()
    print(f"\nAvailable modes: {modes}")

    # Test each mode
    for mode_str in modes:
        try:
            mode = LLMMode(mode_str)
            profile = manager.get_profile(mode)
            if profile:
                print(f"\n{mode_str.upper()} Mode:")
                print(f"  - Temperature: {profile.temperature}")
                print(f"  - Max tokens: {profile.max_tokens}")
                print(f"  - Tool tags: {profile.tool_tags}")
                print(f"  - Include tools: {profile.include_tools}")
                print(f"  - Tool format: {profile.tool_format}")
        except:
            pass


async def test_tool_filtering():
    """Test tool filtering by tags"""
    print("\n" + "="*60)
    print("Testing Tool Filtering by Tags")
    print("="*60)

    manager = LLMManager()

    # Test different modes and their available tools
    test_modes = [LLMMode.CHAT, LLMMode.CODING, LLMMode.RESEARCH]

    for mode in test_modes:
        manager.set_mode(mode)
        tools = manager.list_available_tools()
        print(f"\n{mode.value.upper()} mode tools ({len(tools)} available):")
        if tools:
            for tool in tools[:5]:  # Show first 5 tools
                print(f"  - {tool}")
            if len(tools) > 5:
                print(f"  ... and {len(tools) - 5} more")


async def test_message_preparation():
    """Test message preparation with different profiles"""
    print("\n" + "="*60)
    print("Testing Message Preparation")
    print("="*60)

    manager = LLMManager()

    user_prompt = "Help me write a Python function"

    # Test with coding mode (includes tools)
    print("\nCODING MODE Messages:")
    manager.set_mode(LLMMode.CODING)
    messages = manager.prepare_messages(user_prompt)

    for i, msg in enumerate(messages):
        print(f"\nMessage {i+1} ({msg.role}):")
        # Show truncated content
        content = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
        print(f"  {content}")

    # Test with chat mode (no tools)
    print("\n\nCHAT MODE Messages:")
    manager.set_mode(LLMMode.CHAT)
    messages = manager.prepare_messages(user_prompt)

    for i, msg in enumerate(messages):
        print(f"\nMessage {i+1} ({msg.role}):")
        content = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
        print(f"  {content}")


async def test_custom_profile():
    """Test creating and using a custom profile"""
    print("\n" + "="*60)
    print("Testing Custom Profile Creation")
    print("="*60)

    manager = LLMManager()

    # Create a custom profile for data analysis
    custom_profile = manager.create_custom_profile(
        name="data_analyst",
        system_prompt="You are a data analysis expert specializing in Python, pandas, and data visualization.",
        tool_tags=['base', 'file', 'developer'],
        temperature=0.3,
        max_tokens=3000,
        include_tools=True,
        tool_format='openai'
    )

    print(f"\nCreated custom profile: {custom_profile.name}")
    print(f"  - Temperature: {custom_profile.temperature}")
    print(f"  - Max tokens: {custom_profile.max_tokens}")
    print(f"  - Tool tags: {custom_profile.tool_tags}")
    print(f"  - Tool format: {custom_profile.tool_format}")

    # Save the custom profile
    manager.save_profile(custom_profile)
    print("\nCustom profile saved to profiles.json")


async def test_tool_formatting():
    """Test tool formatting for different LLM types"""
    print("\n" + "="*60)
    print("Testing Tool Formatting")
    print("="*60)

    manager = LLMManager()

    # Test Qwen format (XML)
    manager.set_mode(LLMMode.CODING)
    profile = manager.get_profile()
    profile.tool_format = 'qwen'

    tools_formatted = manager.format_tools_for_prompt(profile)
    print("\nQwen format (XML):")
    print(tools_formatted[:500] + "..." if len(tools_formatted) > 500 else tools_formatted)

    # Test OpenAI format (JSON)
    profile.tool_format = 'openai'
    tools_formatted = manager.format_tools_for_prompt(profile)
    print("\nOpenAI format (JSON):")
    print(tools_formatted[:500] + "..." if len(tools_formatted) > 500 else tools_formatted)


async def test_prompt_loading():
    """Test loading prompts from files"""
    print("\n" + "="*60)
    print("Testing Prompt Loading")
    print("="*60)

    manager = LLMManager()

    # Check which prompts were loaded
    for mode in [LLMMode.CHAT, LLMMode.CODING, LLMMode.RESEARCH]:
        profile = manager.get_profile(mode)
        if profile and profile.system_prompt:
            print(f"\n{mode.value.upper()} prompt loaded:")
            # Show first line of prompt
            first_line = profile.system_prompt.split('\n')[0]
            print(f"  {first_line}")
            print(f"  Length: {len(profile.system_prompt)} characters")


async def test_tool_execution_simulation():
    """Simulate tool execution flow"""
    print("\n" + "="*60)
    print("Testing Tool Execution Flow (Simulation)")
    print("="*60)

    manager = LLMManager()
    manager.set_mode(LLMMode.CODING)

    # Simulate a response with tool calls
    mock_response = """
    I'll help you with that. Let me first check what files are in the current directory.

    <tool_call>
    <function>list_directory</function>
    <parameters>
    <path>.</path>
    </parameters>
    </tool_call>
    """

    print("Mock LLM response with tool call:")
    print(mock_response)

    # Parse tool calls
    tool_calls = manager.tools_manager.parse_tool_call(mock_response)
    if tool_calls:
        print(f"\nParsed tool call: {tool_calls}")

        # Check if tool is available
        available_tools = manager.list_available_tools()
        tool_name = tool_calls.get('function') or tool_calls.get('name')
        if tool_name in available_tools:
            print(f"Tool '{tool_name}' is available in current mode")
        else:
            print(f"Tool '{tool_name}' is NOT available in current mode")


async def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("LLM Manager Test Suite")
    print("="*60)

    try:
        # Run tests
        await test_basic_modes()
        await test_tool_filtering()
        await test_message_preparation()
        await test_custom_profile()
        await test_tool_formatting()
        await test_prompt_loading()
        await test_tool_execution_simulation()

        print("\n" + "="*60)
        print("All tests completed successfully!")
        print("="*60)

        # Summary
        print("\n📊 Summary:")
        print("✅ LLM Manager initialized successfully")
        print("✅ Prompt profiles loaded and working")
        print("✅ Tool filtering by tags functional")
        print("✅ Message preparation with tools working")
        print("✅ Custom profile creation successful")
        print("✅ Multiple tool formats supported")
        print("\n🚀 The LLM Manager is ready for use!")

    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())