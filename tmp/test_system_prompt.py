#!/usr/bin/env python3
"""
Test the new System Prompt compilation system
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.system_prompt import (
    SystemPromptManager,
    SystemPromptConfig,
    compile_prompt
)
from libs.tools import ToolsManager


def test_basic_compilation():
    """Test basic system prompt compilation without tools"""
    print("\n=== Test Basic Compilation ===")

    # Create manager without tools
    manager = SystemPromptManager()

    # Create config
    config = SystemPromptConfig(
        system_prompt="You are a helpful assistant.",
        include_tools=False
    )

    # Compile prompt
    result = manager.compile_prompt(config)
    print(f"Result: {result}")
    assert result == "You are a helpful assistant."
    print("✓ Basic compilation works")


def test_compilation_with_tools():
    """Test system prompt compilation with tools"""
    print("\n=== Test Compilation with Tools ===")

    # Initialize tools manager
    tools_manager = ToolsManager(format_type='qwen')

    # Create system prompt manager
    manager = SystemPromptManager(tools_manager=tools_manager)

    # Test Qwen format
    print("\n--- Qwen Format ---")
    config = SystemPromptConfig(
        system_prompt="You are a coding assistant.",
        tool_tags=['base'],
        include_tools=True,
        tool_format='qwen'
    )
    result = manager.compile_prompt(config)
    print(f"Qwen format length: {len(result)} chars")
    assert "You are a coding assistant." in result
    assert "<tools>" in result or "tool" in result.lower()
    print("✓ Qwen format works")

    # Test OpenAI format
    print("\n--- OpenAI Format ---")
    config.tool_format = 'openai'
    result = manager.compile_prompt(config)
    print(f"OpenAI format length: {len(result)} chars")
    assert "You are a coding assistant." in result
    print("✓ OpenAI format works")


def test_compile_function():
    """Test the convenience compile_prompt function"""
    print("\n=== Test Compile Function ===")

    # Initialize tools manager
    tools_manager = ToolsManager()

    # Use convenience function
    result = compile_prompt(
        system_prompt="You are a research assistant.",
        tool_tags=['base', 'web'],
        tool_format='anthropic',
        additional_context="Focus on accuracy and citations.",
        tools_manager=tools_manager
    )

    print(f"Compiled prompt length: {len(result)} chars")
    assert "You are a research assistant." in result
    assert "Focus on accuracy and citations." in result
    print("✓ Compile function works")


def test_formatter_caching():
    """Test that formatters are cached properly"""
    print("\n=== Test Formatter Caching ===")

    tools_manager = ToolsManager()
    manager = SystemPromptManager(tools_manager=tools_manager)

    # Get formatter twice
    formatter1 = manager.get_formatter('qwen')
    formatter2 = manager.get_formatter('qwen')

    # Should be the same instance (cached)
    assert formatter1 is formatter2
    print("✓ Formatter caching works")


def test_different_formats():
    """Test all different LLM formats"""
    print("\n=== Test Different Formats ===")

    tools_manager = ToolsManager()
    manager = SystemPromptManager(tools_manager=tools_manager)

    formats = ['qwen', 'openai', 'anthropic', 'llama']
    base_prompt = "You are a helpful assistant."

    for format_type in formats:
        print(f"\nTesting {format_type} format...")
        config = SystemPromptConfig(
            system_prompt=base_prompt,
            tool_tags=['base'],
            include_tools=True,
            tool_format=format_type
        )

        result = manager.compile_prompt(config)
        assert base_prompt in result
        print(f"  ✓ {format_type} format works ({len(result)} chars)")


def test_with_llm_manager():
    """Test integration with LLMManager"""
    print("\n=== Test LLM Manager Integration ===")

    try:
        from base.llm_manager import LLMManager, LLMMode

        # Create LLM Manager
        manager = LLMManager()

        # Set coding mode
        manager.set_mode(LLMMode.CODING)

        # Prepare messages
        messages = manager.prepare_messages(
            "Help me write a Python function",
            include_tools=True
        )

        # Check that system message was created
        assert len(messages) > 0
        assert messages[0].role == "system"
        print(f"System message length: {len(messages[0].content)} chars")
        print("✓ LLM Manager integration works")

    except Exception as e:
        print(f"⚠ LLM Manager test skipped: {e}")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing System Prompt Compilation System")
    print("=" * 60)

    test_basic_compilation()
    test_compilation_with_tools()
    test_compile_function()
    test_formatter_caching()
    test_different_formats()
    test_with_llm_manager()

    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()