#!/usr/bin/env python3
"""
Simple streaming LLM app with tools support.
Tests streaming, tools execution, system prompts, and logging.
Uses only public APIs from the libs.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Core streaming
from libs.llm_stream.api import LLMClient, ConnectionStatus, LLMEndpoint

# Tools support
from libs.tools.api import ToolsManager, execute_tool, list_tools

# System prompts
from libs.system_prompt.api import compile_prompt

# Response parsing
from libs.response_parser.api import is_tool_response, parse_response

# Configuration and logging
from base.config import Config
from libs.logging_manager.api import init as init_logging, create_logger, info, debug, error


class SimpleStreamingApp:
    """Simple app that demonstrates streaming with tools support."""

    def __init__(self):
        """Initialize the app with config, logging, and tools."""
        # Load configuration
        self.config = Config()

        # Initialize logging
        init_logging()
        create_logger("app")
        create_logger("tools")
        create_logger("llm")

        info("app", "Initializing Simple Streaming App")

        # Setup tools manager
        self.tools_manager = ToolsManager(format_type='qwen')
        info("tools", f"Loaded {len(list_tools(manager=self.tools_manager))} tools")

        # Setup LLM endpoint from config
        llm_config = self.config.get('llm_server', {})
        self.endpoint = LLMEndpoint(
            host=llm_config.get('host', 'localhost'),
            port=llm_config.get('port', 8080),
            path=llm_config.get('endpoint', '/v1/chat/completions'),
            model=llm_config.get('model', 'qwen2.5-coder:32b'),
            temperature=llm_config.get('temperature', 0.7),
            max_tokens=llm_config.get('max_tokens', 4096)
        )

        # Create LLM client
        self.client = LLMClient(endpoint=self.endpoint)

        # Track response for tool parsing
        self.current_response = ""
        self.conversation_history = []

    def compile_system_prompt(self):
        """Compile system prompt with tools."""
        info("app", "Compiling system prompt with tools")

        # Compile with base tools
        system_prompt = compile_prompt(
            system_prompt_file="system_prompt.md",
            tool_tags=['base', 'developer'],
            include_tools=True,
            tool_format='qwen',
            tools_manager=self.tools_manager,
            prompts_dir=Path(__file__).parent.parent / "prompts"
        )

        debug("app", f"System prompt length: {len(system_prompt)} chars")
        return system_prompt

    def on_token(self, token: str, is_complete: bool):
        """Handle streaming tokens from LLM."""
        if not is_complete:
            # Accumulate response
            self.current_response += token
            print(token, end="", flush=True)
        else:
            # Response complete
            print("\n")
            info("llm", "Response complete", length=len(self.current_response))

    def on_status(self, status: ConnectionStatus):
        """Handle connection status changes."""
        debug("llm", f"Connection status: {status.name}")

        if status == ConnectionStatus.ERROR:
            error("llm", "Connection error occurred")
        elif status == ConnectionStatus.DISCONNECTED:
            info("llm", "Disconnected from LLM server")

    async def process_tool_calls(self, response_text: str):
        """Check for and execute any tool calls in the response."""
        # Check if response contains tool calls
        if is_tool_response(response_text, 'qwen'):
            info("tools", "Tool calls detected in response")

            # Parse the response
            parsed = parse_response(response_text, 'qwen')

            # Execute each tool call
            tool_results = []
            for tool_call in parsed.tool_calls:
                info("tools", f"Executing tool: {tool_call.function}",
                     params=tool_call.parameters)

                try:
                    result = await execute_tool(
                        tool_call.function,
                        tool_call.parameters,
                        self.tools_manager
                    )
                    tool_results.append({
                        "tool": tool_call.function,
                        "result": result
                    })
                    info("tools", f"Tool {tool_call.function} executed successfully")
                except Exception as e:
                    error("tools", f"Tool execution failed: {e}",
                          tool=tool_call.function)
                    tool_results.append({
                        "tool": tool_call.function,
                        "error": str(e)
                    })

            return tool_results

        return None

    async def chat(self, user_message: str):
        """Send a message and handle the streaming response."""
        info("app", "Processing user message", length=len(user_message))

        # Reset current response
        self.current_response = ""

        # Build messages with history
        messages = []

        # Add system prompt
        system_prompt = self.compile_system_prompt()
        messages.append({
            "role": "system",
            "content": system_prompt
        })

        # Add conversation history
        messages.extend(self.conversation_history)

        # Add user message
        messages.append({
            "role": "user",
            "content": user_message
        })

        # Send to LLM with streaming
        info("llm", "Sending request to LLM server")

        # Send messages (the client handles the rest)
        self.client.send(
            data=messages,  # Just pass the messages list
            response_callback=self.on_token,
            status_callback=self.on_status
        )

        # Wait for streaming to complete
        while self.client.status == ConnectionStatus.STREAMING:
            await asyncio.sleep(0.1)

        # Check for tool calls
        tool_results = await self.process_tool_calls(self.current_response)

        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": self.current_response
        })

        # If tools were executed, continue conversation with results
        if tool_results:
            info("app", f"Executed {len(tool_results)} tools, continuing conversation")

            # Format tool results as a follow-up message
            tool_results_msg = "Tool execution results:\n"
            for result in tool_results:
                if "error" in result:
                    tool_results_msg += f"- {result['tool']}: Error - {result['error']}\n"
                else:
                    tool_results_msg += f"- {result['tool']}: {result['result']}\n"

            # Continue the conversation with tool results
            await self.chat(tool_results_msg)

    async def run_interactive(self):
        """Run an interactive chat session."""
        print("\n=== Simple Streaming LLM App with Tools ===")
        print("Type 'quit' to exit, 'tools' to list available tools\n")

        while True:
            try:
                # Get user input
                user_input = input("\nYou: ").strip()

                if user_input.lower() == 'quit':
                    info("app", "User requested quit")
                    break

                if user_input.lower() == 'tools':
                    # List available tools
                    tools = list_tools(manager=self.tools_manager)
                    print("\nAvailable tools:")
                    for tool in tools:
                        print(f"  - {tool['name']}: {tool['description']}")
                    continue

                if not user_input:
                    continue

                # Process the message
                print("\nAssistant: ", end="")
                await self.chat(user_input)

            except KeyboardInterrupt:
                info("app", "Interrupted by user")
                break
            except Exception as e:
                error("app", f"Error in chat loop: {e}")
                print(f"\nError: {e}")

        print("\nGoodbye!")
        info("app", "Application shutting down")


async def main():
    """Main entry point."""
    # Create and run the app
    app = SimpleStreamingApp()

    # Test with a few example messages
    print("\n=== Testing Streaming with Tools ===\n")

    # Test 1: Simple question
    print("Test 1: Simple question")
    print("-" * 40)
    print("You: What is 2 + 2?")
    print("Assistant: ", end="")
    await app.chat("What is 2 + 2?")

    # Test 2: Tool usage - calculate
    print("\nTest 2: Tool usage - calculation")
    print("-" * 40)
    print("You: Calculate the square root of 144")
    print("Assistant: ", end="")
    await app.chat("Calculate the square root of 144")

    # Test 3: Tool usage - file operation
    print("\nTest 3: Tool usage - file reading")
    print("-" * 40)
    print("You: Read the contents of config.json")
    print("Assistant: ", end="")
    await app.chat("Read the first 5 lines of the config.json file")

    # Run interactive mode
    print("\n" + "=" * 50)
    await app.run_interactive()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())