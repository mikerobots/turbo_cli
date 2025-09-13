#!/usr/bin/env python3
"""
Example of integrating the new tool system with an LLM chat application.
Demonstrates how to:
1. Load tools dynamically
2. Format them for the LLM
3. Parse tool calls from LLM responses
4. Execute tools and return results
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.tools import ToolsManager
from libs.llm_stream import connect_with_config, Message


class ToolEnabledChat:
    """Example chat system with tool support."""
    
    def __init__(self, llm_format='qwen'):
        """
        Initialize the tool-enabled chat system.
        
        Args:
            llm_format: The LLM format to use ('qwen', 'openai', 'anthropic', 'llama')
        """
        self.tools_manager = ToolsManager(format_type=llm_format)
        self.llm_client = connect_with_config()
        self.conversation = []
        
    def get_system_prompt_with_tools(self):
        """Generate system prompt that includes tool definitions."""
        base_prompt = """You are a helpful assistant with access to various tools.
When you need to use a tool, respond with the appropriate tool call format.
After using a tool, incorporate the results into your response naturally.

"""
        # Add tool definitions in the appropriate format
        tools_formatted = self.tools_manager.format_tools()
        
        if self.tools_manager.format_type == 'qwen':
            # For Qwen, add instructions about XML format
            base_prompt += """To use a tool, respond with:
<tool_call>
<function=tool_name>
<parameter=param_name>value</parameter>
</function>
</tool_call>

Available tools:
"""
            base_prompt += tools_formatted
            
        elif self.tools_manager.format_type == 'llama':
            # For Llama, the formatted tools already include instructions
            base_prompt += tools_formatted
            
        else:
            # For OpenAI/Anthropic, tools are typically passed separately
            # but for this example, we'll include them in the prompt
            base_prompt += f"Available tools: {tools_formatted}"
        
        return base_prompt
    
    async def process_message(self, user_message: str) -> str:
        """
        Process a user message, potentially using tools.
        
        Args:
            user_message: The user's input message
            
        Returns:
            The assistant's response
        """
        # Add user message to conversation
        self.conversation.append(Message("user", user_message))
        
        # Get response from LLM
        messages = [
            Message("system", self.get_system_prompt_with_tools()),
            *self.conversation
        ]
        
        # For this example, we'll simulate an LLM response
        # In real use, you'd call: response = await self.llm_client.chat(messages)
        response = self._simulate_llm_response(user_message)
        
        # Check if response contains a tool call
        tool_call = self.tools_manager.parse_tool_call(response)
        
        if tool_call:
            # Execute the tool
            tool_result = await self._execute_tool_call(tool_call)
            
            # Add tool result to conversation context
            tool_response = f"Tool '{tool_call['function']}' returned: {tool_result}"
            
            # Get final response incorporating tool result
            # In real use, you'd call LLM again with the tool result
            final_response = self._format_tool_response(tool_call, tool_result)
        else:
            final_response = response
        
        # Add assistant response to conversation
        self.conversation.append(Message("assistant", final_response))
        
        return final_response
    
    async def _execute_tool_call(self, tool_call: dict) -> dict:
        """Execute a parsed tool call."""
        try:
            result = await self.tools_manager.execute_tool(
                tool_call['function'],
                tool_call['parameters']
            )
            return result
        except Exception as e:
            return {"error": str(e)}
    
    def _simulate_llm_response(self, user_message: str) -> str:
        """Simulate LLM responses for demonstration."""
        if "calculate" in user_message.lower() or "math" in user_message.lower():
            # Simulate a calculation request
            if self.tools_manager.format_type == 'qwen':
                return """I'll help you with that calculation.

<tool_call>
<function=calculate>
<parameter=expression>2 + 2 * 3</parameter>
<parameter=precision>2</parameter>
</function>
</tool_call>"""
            elif self.tools_manager.format_type == 'llama':
                return """I'll calculate that for you.

FUNCTION: calculate PARAMS: {"expression": "2 + 2 * 3", "precision": 2}"""
        
        elif "read" in user_message.lower() and "readme" in user_message.lower():
            # Simulate a file read request
            if self.tools_manager.format_type == 'qwen':
                return """I'll read the README file for you.

<tool_call>
<function=read_file>
<parameter=file_path>/home/mike/cli/README.md</parameter>
<parameter=limit>10</parameter>
</function>
</tool_call>"""
        
        # Default response without tools
        return "I understand your request. How can I help you with that?"
    
    def _format_tool_response(self, tool_call: dict, tool_result: dict) -> str:
        """Format the final response after tool execution."""
        if tool_call['function'] == 'calculate':
            if 'error' in tool_result:
                return f"I encountered an error calculating: {tool_result['error']}"
            else:
                return f"The result of {tool_result.get('expression', 'the calculation')} is {tool_result.get('result', 'unknown')}"
        
        elif tool_call['function'] == 'read_file':
            if 'error' in tool_result:
                return f"I couldn't read the file: {tool_result['error']}"
            else:
                lines = tool_result.get('lines_read', 0)
                total = tool_result.get('total_lines', 0)
                content_preview = tool_result.get('content', '')[:200]
                return f"I've read {lines} lines from the file (total: {total} lines). Here's the beginning:\n\n{content_preview}..."
        
        return f"Tool execution completed: {tool_result}"


async def interactive_demo():
    """Run an interactive demo of the tool-enabled chat."""
    print("=" * 60)
    print("TOOL-ENABLED CHAT DEMO")
    print("=" * 60)
    print("\nAvailable LLM formats: qwen, openai, anthropic, llama")
    
    # Let user choose format
    format_choice = input("Choose LLM format (default: qwen): ").strip() or 'qwen'
    
    try:
        chat = ToolEnabledChat(llm_format=format_choice)
        print(f"\n✅ Initialized with {format_choice} format")
        print(f"📦 Loaded tools: {', '.join(chat.tools_manager.list_tools())}")
    except ValueError as e:
        print(f"❌ {e}")
        return
    
    print("\n" + "-" * 60)
    print("Chat Interface (type 'quit' to exit)")
    print("-" * 60)
    
    while True:
        user_input = input("\nYou: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("Goodbye!")
            break
        
        response = await chat.process_message(user_input)
        print(f"\nAssistant: {response}")


async def automated_demo():
    """Run an automated demo showing different scenarios."""
    print("=" * 60)
    print("AUTOMATED TOOL DEMO")
    print("=" * 60)
    
    # Test with different formats
    for format_type in ['qwen', 'llama']:
        print(f"\n\n🔧 Testing with {format_type.upper()} format:")
        print("-" * 40)
        
        chat = ToolEnabledChat(llm_format=format_type)
        
        # Test calculation
        print("\n1. Testing calculation:")
        response = await chat.process_message("Can you calculate 2 + 2 * 3?")
        print(f"   Response: {response}")
        
        # Test file reading
        print("\n2. Testing file reading:")
        response = await chat.process_message("Read the README file")
        print(f"   Response: {response[:150]}...")


async def main():
    """Main entry point."""
    print("\nChoose demo mode:")
    print("1. Interactive chat")
    print("2. Automated demo")
    
    choice = input("\nEnter choice (1 or 2): ").strip()
    
    if choice == '1':
        await interactive_demo()
    elif choice == '2':
        await automated_demo()
    else:
        print("Invalid choice")


if __name__ == "__main__":
    asyncio.run(main())