#!/usr/bin/env python3
"""
Simple CLI application that supports text responses and tool calls.
Manages a 192K context window and logs all LLM prompts.
"""

import sys
import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List

# Add parent directory to path to import libs
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import Response, ToolCall, parse_response, extract_tool_calls
from libs.logging_manager import create_logger, info, error, debug, LogLevel
from libs.system_prompt import compile_prompt
from libs.config_manager import load_config
from libs.llm_stream import stream, send, LLMEndpoint
from libs.messaging import (
    ConversationManager,
    create_message,
    format_messages_for_llm
)
from libs.response_validator import validate_response, ValidationLevel
from libs.tools import ToolsManager


class SimpleCLI:
    """Simple CLI application with LLM and tool support."""

    def __init__(self, debug_mode=False):
        """Initialize the CLI application."""
        self.debug_mode = debug_mode

        # Initialize logging
        create_logger("cli", level=LogLevel.INFO)
        create_logger("llm_prompts", level=LogLevel.DEBUG)
        create_logger("tools", level=LogLevel.INFO)

        info("cli", "Initializing Simple CLI application")

        # Load configuration
        self.config = load_config()

        # Initialize conversation manager
        # Note: For 192K context window management, we'll track this separately
        self.conversation_manager = ConversationManager()
        self.max_context_length = 768000  # ~192K tokens (4 chars per token)

        # Initialize tools manager
        project_root = Path(__file__).parent.parent
        self.tools_manager = ToolsManager(
            root_dir=str(project_root),
            format_type='qwen'
        )

        # Get available tools
        self.available_tools = self.tools_manager.list_tools()
        info("cli", f"Loaded {len(self.available_tools)} tools")

        # Compile system prompt with tool definitions
        self.system_prompt = self._compile_system_prompt()

        # Initialize LLM endpoint
        llm_config = self.config.get("llm_server", {})
        self.llm_endpoint = LLMEndpoint(
            host=llm_config.get("host", "localhost"),
            port=llm_config.get("port", 8080),
            path=llm_config.get("endpoint", "/v1/chat/completions"),
            temperature=llm_config.get("temperature", 0.7),
            max_tokens=llm_config.get("max_tokens", 65536)  # Default to 65K if not in config
        )

        # Response buffer for streaming
        self.response_buffer = ""

    def _compile_system_prompt(self) -> str:
        """Compile system prompt with tool definitions."""
        # Get base system prompt
        prompt_file = Path(__file__).parent.parent / "prompts" / "system_prompt.md"

        # Compile with tool definitions
        compiled = compile_prompt(
            system_prompt_file=str(prompt_file) if prompt_file.exists() else None,
            system_prompt="You are a helpful AI assistant." if not prompt_file.exists() else None,
            include_tools=True,
            tool_format='qwen',
            tools_manager=self.tools_manager
        )

        return compiled

    async def process_input(self, user_input: str) -> str:
        """Process user input and return response."""
        if user_input:  # Only log if there's actual input
            info("cli", f"Processing user input: {user_input[:100]}...")

        # Add user message to conversation if not empty
        if user_input:
            self.conversation_manager.add_user_message(user_input)

        # Prepare messages for LLM
        messages = self._prepare_messages()

        # Log the prompt being sent
        debug("llm_prompts", "Sending prompt to LLM", messages=json.dumps(messages, indent=2))

        # Stream response from LLM
        response_text = ""
        tool_calls = []

        # Stream the response using async approach
        from libs.llm_stream.api import LLMClient
        import asyncio
        import threading

        client = LLMClient(self.llm_endpoint)

        # Use threading event for completion
        complete_event = threading.Event()
        response_chunks = []

        def on_token(token: str, is_complete: bool):
            nonlocal response_text
            if not is_complete:
                response_chunks.append(token)
            else:
                response_text = ''.join(response_chunks)
                complete_event.set()

        # Start streaming in background
        client.send(messages, on_token)

        # Wait for completion with timeout
        if not complete_event.wait(timeout=30):
            error("cli", "Timeout waiting for LLM response")
            response_text = ''.join(response_chunks)  # Use what we have so far

        # Log the raw response for debugging
        debug("cli", f"Raw LLM response (first 500 chars): {response_text[:500]}")

        # If debug mode, dump the full raw response
        if self.debug_mode:
            print("\n=== DEBUG: RAW LLM RESPONSE ===")
            print(response_text)
            print("=== END DEBUG ===\n")

        # Only print non-tool-call content
        # Check if this is a tool call response
        if "<tool_call>" in response_text or "<function=" in response_text:
            # Don't print tool calls, they'll be executed silently
            info("cli", "Received tool call from LLM, executing...")
        else:
            # Print regular text responses
            if not self.debug_mode:  # Don't double-print in debug mode
                print(response_text)

        # Parse response for tool calls
        try:
            parsed = parse_response(response_text, format_type='qwen')
        except Exception as e:
            error("cli", f"Failed to parse response: {e}")
            # If parsing fails, treat as regular text
            print(response_text)
            return response_text

        if parsed.has_tool_calls:
            tool_calls = [tc.to_dict() for tc in parsed.tool_calls]
            info("cli", f"Detected {len(tool_calls)} tool calls")
            debug("cli", f"Tool calls: {json.dumps(tool_calls, indent=2)}")

            # Use the parsed Response object for validation
            response_obj = parsed

            # Validate the response
            validation_result = validate_response(
                response_obj,
                tools_manager=self.tools_manager,
                level=ValidationLevel.NORMAL
            )

            if not validation_result.is_valid:
                # If validation fails, ask LLM to correct
                error_msg = self._format_validation_errors(validation_result.errors)
                error("cli", "Tool call validation failed", errors=[e.__dict__ for e in validation_result.errors])

                # Add assistant's attempted response
                self.conversation_manager.add_assistant_message(
                    parsed.text + "\n[Tool calls attempted but failed validation]"
                )

                # Add error message and request correction
                self.conversation_manager.add_user_message(
                    f"Your tool call had errors:\n{error_msg}\nPlease correct and try again."
                )

                # Recursively process to get corrected response
                return await self.process_input("")

            # Execute valid tool calls
            tool_results = await self._execute_tool_calls(tool_calls)

            # Add assistant message that made the tool calls
            # Don't include tool_calls field as it causes issues with the LLM server
            assistant_content = parsed.text if parsed.text else "I'll help you with that."
            tool_call_msg = {
                "role": "assistant",
                "content": assistant_content
            }
            self.conversation_manager.messages.append(tool_call_msg)

            # Add tool results as user messages with proper formatting for Qwen
            for result in tool_results:
                # Print tool result for user to see
                print(f"\nTool Result:\n{json.dumps(result['result'], indent=2)}\n")

                # Format the tool result with the tags the LLM expects
                formatted_result = (
                    f"<tool_response>\n"
                    f"<output>\n"
                    f"{json.dumps(result['result'], indent=2)}\n"
                    f"</output>\n"
                    f"</tool_response>"
                )
                tool_result_msg = {
                    "role": "user",
                    "content": formatted_result
                }
                self.conversation_manager.messages.append(tool_result_msg)

            # Get final response from LLM after it processes the tool results
            info("cli", "Getting LLM response after tool execution")
            return await self._get_final_response()

        else:
            # Add assistant response to conversation
            self.conversation_manager.add_assistant_message(response_text)

            return response_text

    def _prepare_messages(self) -> List[Dict[str, Any]]:
        """Prepare messages for LLM including system prompt."""
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]

        # Add conversation history
        for msg in self.conversation_manager.get_all_messages():
            # Skip system messages as we already added them
            if msg["role"] != "system":
                messages.append(msg)

        return messages

    def _format_prompt_for_llm(self, messages: List[Dict[str, Any]]) -> str:
        """Format messages for the LLM API."""
        # For chat completions endpoint
        request = {
            "messages": messages,
            "temperature": self.config.get("llm_server", {}).get("temperature", 0.7),
            "max_tokens": self.config.get("llm_server", {}).get("max_tokens", 65536),
            "stream": True
        }

        return json.dumps(request)

    def _format_validation_errors(self, errors: List) -> str:
        """Format validation errors for display."""
        error_lines = []
        for error in errors:
            error_lines.append(f"- {error.type.value}: {error.message}")
            if error.details:
                for key, value in error.details.items():
                    error_lines.append(f"  {key}: {value}")

        return "\n".join(error_lines)

    async def _execute_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute tool calls and return results."""
        results = []

        for i, tool_call in enumerate(tool_calls):
            # Tool calls from parser have 'function' and 'parameters' fields
            tool_name = tool_call.get("function", "")
            tool_args = tool_call.get("parameters", {})
            tool_id = f"call_{i:03d}"

            # Check if tool name is valid
            if not tool_name:
                error("cli", f"Tool call missing function name: {tool_call}")
                continue

            info("tools", f"Executing tool: {tool_name}", arguments=tool_args)

            try:
                result = await self.tools_manager.execute_tool(tool_name, tool_args)
                results.append({
                    "tool_call_id": tool_id,
                    "result": result
                })
                info("tools", f"Tool execution successful: {tool_name}")
            except Exception as e:
                error("tools", f"Tool execution failed: {tool_name}", error=str(e))
                results.append({
                    "tool_call_id": tool_id,
                    "result": {"error": str(e)}
                })

        return results

    async def _get_final_response(self) -> str:
        """Get final response after tool execution."""
        info("cli", "Getting final response after tool execution")

        # Prepare messages
        messages = self._prepare_messages()

        # Log the prompt
        debug("llm_prompts", "Sending follow-up prompt to LLM", messages=json.dumps(messages, indent=2))

        # Get response using async streaming
        from libs.llm_stream.api import LLMClient
        import threading

        client = LLMClient(self.llm_endpoint)

        # Use threading event for completion
        complete_event = threading.Event()
        response_chunks = []
        response_text = ""

        def on_token(token: str, is_complete: bool):
            nonlocal response_text
            if not is_complete:
                response_chunks.append(token)
                # Stream output in real-time if not in debug mode
                if not self.debug_mode:
                    print(token, end="", flush=True)
            else:
                response_text = ''.join(response_chunks)
                complete_event.set()

        # Start streaming in background
        client.send(messages, on_token)

        # Wait for completion with timeout
        if not complete_event.wait(timeout=30):
            error("cli", "Timeout waiting for final LLM response")
            response_text = ''.join(response_chunks)  # Use what we have so far

        # Add newline after streaming
        if not self.debug_mode and response_text:
            print()  # New line after streamed output

        # If debug mode, dump the final response
        if self.debug_mode and response_text:
            print("\n=== DEBUG: FINAL LLM RESPONSE AFTER TOOL EXECUTION ===")
            print(response_text)
            print("=== END DEBUG ===\n")

        if response_text:
            # Add to conversation
            self.conversation_manager.add_assistant_message(response_text)
        else:
            # Fallback if no response
            print("Tool execution completed successfully.")
            response_text = "Tool execution completed successfully."
            self.conversation_manager.add_assistant_message(response_text)

        return response_text

    async def run(self):
        """Run the CLI in interactive mode."""
        print("Simple CLI - Type 'exit' to quit")
        print("=" * 50)

        while True:
            try:
                # Get user input
                user_input = input("\n> ").strip()

                # Check for exit
                if user_input.lower() in ['exit', 'quit', 'bye']:
                    print("Goodbye!")
                    break

                # Skip empty input
                if not user_input:
                    continue

                # Process input
                await self.process_input(user_input)

            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                error("cli", "Error processing input", error=str(e))
                print(f"\nError: {e}")


async def main():
    """Main entry point."""
    import argparse

    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Simple CLI - AI assistant with tool support')
    parser.add_argument('prompt', nargs='*', help='Direct prompt to execute (non-interactive mode)')
    parser.add_argument('-d', '--debug', action='store_true', help='Debug mode - dump raw LLM responses')
    args = parser.parse_args()

    # Set debug mode globally
    debug_mode = args.debug

    cli = SimpleCLI(debug_mode=debug_mode)

    if args.prompt:
        # Single-shot mode: execute the prompt and exit
        prompt = ' '.join(args.prompt)
        info("cli", f"Single-shot mode with prompt: {prompt}")
        await cli.process_input(prompt)
    else:
        # Interactive mode
        await cli.run()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())