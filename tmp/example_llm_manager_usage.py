#!/usr/bin/env python3
"""
Example usage of the LLM Manager for real-world scenarios.

This script demonstrates how to use the LLM Manager in practical applications.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from base import LLMManager, LLMMode, Message


async def coding_assistant_example():
    """Example: Using coding mode to help with development"""
    print("\n" + "="*60)
    print("Coding Assistant Example")
    print("="*60)

    manager = LLMManager()
    manager.set_mode(LLMMode.CODING)

    # Get available tools for coding mode
    tools = manager.list_available_tools()
    print(f"\nAvailable tools in coding mode: {len(tools)}")
    print(f"Tools: {', '.join(tools[:5])}...")

    # Prepare a coding request
    messages = manager.prepare_messages(
        """Write a Python function that:
        1. Takes a list of numbers
        2. Filters out even numbers
        3. Returns the sum of remaining odd numbers"""
    )

    print("\nRequest prepared with:")
    print(f"- System prompt: {len(messages[0].content)} chars")
    print(f"- User prompt: {len(messages[1].content)} chars")
    print("- Tools included: Yes (file operations, search, etc.)")


async def research_mode_example():
    """Example: Using research mode for information gathering"""
    print("\n" + "="*60)
    print("Research Mode Example")
    print("="*60)

    manager = LLMManager()
    manager.set_mode(LLMMode.RESEARCH)

    # Show profile settings
    profile = manager.get_profile()
    print(f"\nResearch profile settings:")
    print(f"- Temperature: {profile.temperature} (balanced)")
    print(f"- Tool tags: {profile.tool_tags}")
    print(f"- Includes web and research tools")

    # Prepare research request
    messages = manager.prepare_messages(
        "Research the latest trends in quantum computing",
        additional_system="Focus on practical applications and recent breakthroughs."
    )

    print("\nResearch request prepared with specialized prompt")


async def multi_mode_conversation():
    """Example: Switching modes during a conversation"""
    print("\n" + "="*60)
    print("Multi-Mode Conversation Example")
    print("="*60)

    manager = LLMManager()
    conversation_history = []

    # Start with chat mode
    print("\n1. Starting in CHAT mode for casual conversation")
    manager.set_mode(LLMMode.CHAT)
    messages = manager.prepare_messages(
        "Hello! I need help with a project.",
        history=conversation_history
    )
    # Simulate response
    conversation_history.append(Message("user", "Hello! I need help with a project."))
    conversation_history.append(Message("assistant", "Hello! I'd be happy to help with your project."))

    # Switch to coding mode for technical work
    print("2. Switching to CODING mode for technical assistance")
    manager.set_mode(LLMMode.CODING)
    messages = manager.prepare_messages(
        "I need to write a web scraper in Python",
        history=conversation_history
    )
    print(f"   - Now includes {len(manager.list_available_tools())} coding tools")

    # Switch to technical mode for documentation
    print("3. Switching to TECHNICAL mode for documentation")
    manager.set_mode(LLMMode.TECHNICAL)
    messages = manager.prepare_messages(
        "Help me document the API endpoints",
        history=conversation_history
    )
    print(f"   - Temperature lowered to {manager.get_profile().temperature} for precision")


async def custom_profile_example():
    """Example: Creating a specialized profile for data science"""
    print("\n" + "="*60)
    print("Custom Profile Example: Data Science Assistant")
    print("="*60)

    manager = LLMManager()

    # Create specialized data science profile
    profile = manager.create_custom_profile(
        name="data_science",
        system_prompt="""You are a data science expert specializing in:
        - Statistical analysis and modeling
        - Machine learning algorithms
        - Data visualization with matplotlib and seaborn
        - Pandas for data manipulation
        - NumPy for numerical computing

        Always provide code examples with explanations.""",
        tool_tags=['base', 'file', 'developer'],
        temperature=0.4,  # Lower for more consistent technical output
        max_tokens=4000,  # Higher for detailed explanations
        include_tools=True,
        tool_format='openai'
    )

    print("\nCreated specialized data science profile:")
    print(f"- Custom system prompt focused on data science")
    print(f"- Temperature: {profile.temperature} (consistent output)")
    print(f"- Max tokens: {profile.max_tokens} (detailed responses)")
    print(f"- Tools: file operations and development tools")

    # Use the custom profile
    manager.set_mode(LLMMode.CUSTOM)
    messages = manager.prepare_messages(
        "Explain how to perform feature engineering for a classification problem"
    )

    print("\nProfile ready for data science tasks!")


async def tool_integration_example():
    """Example: Working with tools in different formats"""
    print("\n" + "="*60)
    print("Tool Integration Example")
    print("="*60)

    manager = LLMManager()

    # Example with Qwen format (XML)
    print("\n1. Qwen Format (XML-based tools):")
    manager.set_mode(LLMMode.CODING)
    profile = manager.get_profile()
    profile.tool_format = 'qwen'
    tools_xml = manager.format_tools_for_prompt(profile)
    print(f"   - Generated XML tool definitions")
    print(f"   - Size: {len(tools_xml)} chars")

    # Example with OpenAI format (JSON)
    print("\n2. OpenAI Format (JSON function calling):")
    profile.tool_format = 'openai'
    tools_json = manager.format_tools_for_prompt(profile)
    print(f"   - Generated JSON tool definitions")
    print(f"   - Size: {len(tools_json)} chars")

    # Example with selective tool loading
    print("\n3. Selective Tool Loading:")
    file_tools = manager.tools_manager.list_tools(tags=['file'])
    print(f"   - File operation tools: {file_tools}")

    dev_tools = manager.tools_manager.list_tools(tags=['developer'])
    print(f"   - Developer tools: {dev_tools}")


async def main():
    """Run all examples"""
    print("\n" + "🚀"*30)
    print("LLM MANAGER USAGE EXAMPLES")
    print("🚀"*30)

    await coding_assistant_example()
    await research_mode_example()
    await multi_mode_conversation()
    await custom_profile_example()
    await tool_integration_example()

    print("\n" + "="*60)
    print("✅ Examples Complete!")
    print("="*60)
    print("\n💡 Key Takeaways:")
    print("- Use different modes for different tasks")
    print("- Switch modes dynamically during conversations")
    print("- Create custom profiles for specialized needs")
    print("- Tools are automatically filtered by mode")
    print("- Supports multiple LLM formats")
    print("\n🎯 Ready to build intelligent applications!")


if __name__ == "__main__":
    asyncio.run(main())