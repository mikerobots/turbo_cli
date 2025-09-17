#!/usr/bin/env python3
"""
Partial Full CLI - Full CLI functionality with simple print-based output.
No curses UI, just sequential printing for debugging and testing.
Supports 192K context window, message filtering, and tool execution.
"""

import sys
import json
import asyncio
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from collections import deque
import time

# Add parent directory to path to import libs
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import Response, ToolCall, parse_response, extract_tool_calls
from libs.logging_manager import create_logger, info, error, debug, warning, LogLevel
from libs.system_prompt import compile_prompt
from libs.config_manager import load_config
from libs.llm_stream import stream, send, LLMEndpoint
from libs.messaging import (
    ConversationManager,
    create_message,
    format_messages_for_llm,
    format_messages_as_chatml
)
from libs.response_validator import validate_response, ValidationLevel
from libs.tools import ToolsManager


class Colors:
    """ANSI color codes for terminal output."""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    GRAY = '\033[90m'
    WHITE = '\033[97m'


class SimpleDisplay:
    """Simple display that prints to terminal sequentially."""

    def __init__(self):
        self.messages = []
        self.todo_list = []
        self.status = "Ready"

    def print_separator(self, char="-", color=Colors.GRAY):
        """Print a separator line."""
        print(f"{color}{char * 60}{Colors.RESET}")

    def display_message(self, content: str, msg_type: str = "info"):
        """Display a message with appropriate formatting."""
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Color based on type
        if msg_type == "user":
            prefix = f"{Colors.CYAN}[{timestamp}] USER>{Colors.RESET}"
        elif msg_type == "assistant":
            prefix = f"{Colors.GREEN}[{timestamp}] AI>{Colors.RESET}"
        elif msg_type == "error":
            prefix = f"{Colors.RED}[{timestamp}] ERROR>{Colors.RESET}"
        elif msg_type == "warning":
            prefix = f"{Colors.YELLOW}[{timestamp}] WARN>{Colors.RESET}"
        elif msg_type == "success":
            prefix = f"{Colors.GREEN}[{timestamp}] ✓{Colors.RESET}"
        elif msg_type == "tool":
            prefix = f"{Colors.MAGENTA}[{timestamp}] TOOL>{Colors.RESET}"
        else:
            prefix = f"{Colors.WHITE}[{timestamp}] INFO>{Colors.RESET}"

        print(f"{prefix} {content}")
        self.messages.append((timestamp, msg_type, content))

    def update_status(self, status: str, context_usage: float = 0, tokens: int = 0):
        """Update and display status line."""
        self.status = status

        # Build status line
        status_parts = [f"{Colors.BOLD}{status}{Colors.RESET}"]

        if context_usage > 0:
            color = Colors.RED if context_usage > 90 else Colors.YELLOW if context_usage > 75 else Colors.GREEN
            status_parts.append(f"{color}Context: {context_usage:.1f}%{Colors.RESET}")

        if tokens > 0:
            status_parts.append(f"{Colors.GRAY}Tokens: ~{tokens:,}{Colors.RESET}")

        status_line = " | ".join(status_parts)
        print(f"\r{status_line}", end="\n")

    def display_todos(self, todos: List[Dict]):
        """Display TODO list."""
        if not todos:
            return

        print(f"\n{Colors.YELLOW}📋 Active TODOs:{Colors.RESET}")
        for todo in todos:
            status = todo.get('status', 'pending')
            text = todo.get('text', '')

            if status == 'completed':
                symbol = f"{Colors.GREEN}✓{Colors.RESET}"
            elif status == 'in_progress':
                symbol = f"{Colors.YELLOW}▶{Colors.RESET}"
            else:
                symbol = f"{Colors.GRAY}○{Colors.RESET}"

            print(f"  {symbol} {text}")
        print()

    def clear_screen(self):
        """Clear the screen (simple version)."""
        print("\n" * 3)
        self.print_separator("=", Colors.CYAN)
        print(f"{Colors.CYAN}🔄 Screen cleared - Starting fresh{Colors.RESET}")
        self.print_separator("=", Colors.CYAN)
        print()

    def show_streaming_indicator(self, active=True):
        """Show streaming indicator."""
        if active:
            print(f"{Colors.YELLOW}● Streaming...{Colors.RESET}", end="\r")
        else:
            print(" " * 20, end="\r")  # Clear the line


class PartialFullCLI:
    """Partial Full CLI with print-based output for debugging."""

    def __init__(self):
        """Initialize the partial full CLI application."""
        # Initialize logging
        create_logger("partial_cli", level=LogLevel.INFO)
        create_logger("llm_prompts", level=LogLevel.DEBUG)
        create_logger("tools", level=LogLevel.INFO)
        create_logger("context", level=LogLevel.DEBUG)

        info("partial_cli", "Initializing Partial Full CLI application")

        # Load configuration
        self.config = load_config()

        # Initialize display
        self.display = SimpleDisplay()

        # Initialize conversation manager with 192K context limit
        self.conversation_manager = ConversationManager()
        self.max_context_tokens = 192000  # 192K tokens
        self.max_context_chars = self.max_context_tokens * 4  # Approx 4 chars per token
        self.context_warning_threshold = 150000  # Warn at 150K tokens

        # Initialize tools manager
        project_root = Path(__file__).parent.parent
        self.tools_manager = ToolsManager(
            root_dir=str(project_root),
            format_type='qwen'
        )

        # Get available tools
        self.available_tools = self.tools_manager.list_tools()
        info("partial_cli", f"Loaded {len(self.available_tools)} tools")

        # Compile system prompt with custom prompt for brevity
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

        # State management
        self.streaming = False
        self.stream_interrupt = threading.Event()
        self.response_buffer = ""
        self.todo_list = []  # Track TODO items from responses
        self.token_count = 0
        self.running = True

        # Commands
        self.commands = {
            '/clear': self.cmd_clear,
            '/help': self.cmd_help,
            '/todos': self.cmd_todos,
            '/context': self.cmd_context,
            '/exit': self.cmd_exit,
            '/quit': self.cmd_exit,
        }

    def _compile_system_prompt(self) -> str:
        """Compile system prompt with tool definitions."""
        # Use our custom prompt
        prompt_file = Path(__file__).parent.parent / "prompts" / "full_cli_system.md"

        # Compile with tool definitions for better reliability
        compiled = compile_prompt(
            system_prompt_file=str(prompt_file) if prompt_file.exists() else None,
            system_prompt="You are a helpful AI assistant. Be brief and direct." if not prompt_file.exists() else None,
            include_tools=True,  # Include tools for better success rate (81% vs 54%)
            tool_format='qwen',
            tools_manager=self.tools_manager
        )

        return compiled

    def _calculate_context_usage(self) -> float:
        """Calculate context usage percentage."""
        total_chars = sum(len(json.dumps(msg)) for msg in self.conversation_manager.get_all_messages())
        return (total_chars / self.max_context_chars) * 100

    def _should_compact_context(self) -> bool:
        """Check if context should be compacted."""
        usage = self._calculate_context_usage()
        return usage > 80  # Compact at 80% usage

    def update_status(self):
        """Update status display."""
        context_usage = self._calculate_context_usage()
        self.display.update_status("Ready", context_usage, self.token_count)

    async def process_input(self, user_input: str) -> None:
        """Process user input and generate response."""
        # Check for commands
        if user_input.startswith('/'):
            await self.handle_command(user_input)
            return

        # Display user message
        self.display.display_message(user_input, "user")

        # Add user message to conversation
        self.conversation_manager.add_user_message(user_input)

        # Check if context needs compacting
        if self._should_compact_context():
            await self.compact_context()

        # Update token count estimate
        self.token_count = sum(len(json.dumps(msg)) for msg in self.conversation_manager.get_all_messages()) // 4
        self.update_status()

        # Prepare messages for LLM
        messages = self._prepare_messages()

        # Log the prompt
        debug("llm_prompts", "Sending prompt to LLM", messages=json.dumps(messages, indent=2))

        # Stream response from LLM
        await self.stream_response(messages)

    async def handle_command(self, command_line: str):
        """Handle slash commands."""
        parts = command_line.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if cmd in self.commands:
            await self.commands[cmd](args)
        else:
            self.display.display_message(f"Unknown command: {cmd}. Type /help for available commands.", "error")

    async def cmd_clear(self, args: str):
        """Clear conversation history."""
        self.conversation_manager.clear_conversation()
        self.todo_list.clear()
        self.token_count = 0

        self.display.clear_screen()
        self.update_status()

    async def cmd_help(self, args: str):
        """Show help information."""
        help_text = """
📚 Available Commands:
  /clear     - Clear conversation history
  /todos     - Show current TODO list
  /context   - Show context usage statistics
  /help      - Show this help message
  /exit      - Exit the application

⌨️  Notes:
  - This is a debug version without curses UI
  - Messages print sequentially to terminal
  - ESC key interrupt not available (use Ctrl+C)
"""
        print(help_text)

    async def cmd_todos(self, args: str):
        """Show current TODO list."""
        if not self.todo_list:
            self.display.display_message("No active TODOs", "info")
        else:
            self.display.display_todos(self.todo_list)

    async def cmd_context(self, args: str):
        """Show context usage statistics."""
        usage = self._calculate_context_usage()
        total_msgs = len(self.conversation_manager.get_all_messages())

        stats = f"""
📊 Context Statistics:
  Usage: {usage:.1f}% of 192K tokens
  Messages: {total_msgs}
  Estimated tokens: ~{self.token_count:,}
  Warning threshold: 150K tokens ({(self.context_warning_threshold/self.max_context_tokens)*100:.0f}%)
  Auto-compact at: 80% usage
"""
        print(stats)

    async def cmd_exit(self, args: str):
        """Exit the application."""
        self.running = False
        print(f"\n{Colors.CYAN}Goodbye!{Colors.RESET}")
        sys.exit(0)

    async def compact_context(self):
        """Compact conversation context to fit within limits."""
        info("context", "Compacting conversation context")
        self.display.display_message("Compacting context to maintain performance...", "warning")

        # Get current messages
        messages = self.conversation_manager.get_all_messages()

        # Keep system messages and compact user/assistant messages
        compacted = []

        # Keep all system messages
        for msg in messages:
            if msg.get("role") == "system":
                compacted.append(msg)

        # Keep only recent messages (last 50% of context)
        non_system_messages = [msg for msg in messages if msg.get("role") != "system"]

        # Calculate how many messages to keep
        total_chars = sum(len(json.dumps(msg)) for msg in non_system_messages)
        target_chars = self.max_context_chars // 2

        # Keep messages from the end until we hit the target
        kept_messages = []
        current_chars = 0
        for msg in reversed(non_system_messages):
            msg_chars = len(json.dumps(msg))
            if current_chars + msg_chars <= target_chars:
                kept_messages.insert(0, msg)
                current_chars += msg_chars
            else:
                break

        # Add a summary message if we removed messages
        if len(non_system_messages) > len(kept_messages):
            removed_count = len(non_system_messages) - len(kept_messages)
            compacted.append({
                "role": "system",
                "content": f"[Previous {removed_count} messages have been removed to maintain context window]"
            })

        # Add the kept messages
        compacted.extend(kept_messages)

        # Update conversation manager
        self.conversation_manager.messages = compacted

        self.display.display_message(f"Context compacted - removed {removed_count} messages", "success")

    def _get_tool_instructions(self) -> str:
        """Get tool instructions to append to user message."""
        from libs.tools.base.formatters import FormatterFactory

        formatter = FormatterFactory.get_formatter('qwen')
        tools_list = self.tools_manager.get_tools_as_dicts()

        # Format tools in Qwen XML style
        tool_text = formatter.format_tools(tools_list)

        # Add instructions for using the tools
        instructions = f"""

# Available Tools

You have access to the following tools to help answer the user's request:

{tool_text}

# How to Use Tools

When you need to use a tool, you MUST respond with a tool call in this EXACT format:

<tool_call>
<function=tool_name>
<parameter=param_name>value</parameter>
<parameter=another_param>another value</parameter>
</function>
</tool_call>

Important:
- ALWAYS use tools when the user asks you to perform actions like reading files, listing directories, running commands, etc.
- For file operations, use absolute paths starting with /home/mike/cli/ or relative paths like tmp/
- You can call multiple tools in sequence if needed
- After each tool execution, you'll receive the results and can continue

Examples:
- To list files: <tool_call><function=list_directory><parameter=path>/home/mike/cli</parameter></function></tool_call>
- To read a file: <tool_call><function=read_file><parameter=file_path>/home/mike/cli/README.md</parameter></function></tool_call>
- To run a command: <tool_call><function=run_shell_command><parameter=command>ls -la</parameter></function></tool_call>"""

        return instructions

    def _prepare_messages(self) -> List[Dict[str, Any]]:
        """Prepare messages for LLM including system prompt."""
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]

        # Add conversation history normally (tools are in system prompt)
        for msg in self.conversation_manager.get_all_messages():
            if msg["role"] != "system":
                messages.append(msg)

        return messages

    async def stream_response(self, messages: List[Dict[str, Any]]):
        """Stream response from LLM with interrupt support."""
        self.streaming = True
        self.stream_interrupt.clear()
        self.response_buffer = ""

        # Format messages as ChatML for logging
        prompt_text = format_messages_as_chatml(messages)

        # Log the full prompt being sent to LLM
        info("partial_cli", f"Sending ChatML prompt to LLM with {len(messages)} messages")

        # Save to text file for easy viewing
        prompt_log_file = Path(__file__).parent.parent / "logs" / "partial_cli_prompts_full.txt"
        prompt_log_file.parent.mkdir(exist_ok=True)

        with open(prompt_log_file, "a") as f:
            f.write("\n" + "="*80 + "\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Messages count: {len(messages)}\n")
            f.write("-"*80 + "\n")
            f.write("Full ChatML prompt as sent to LLM:\n")
            f.write("-"*80 + "\n")
            f.write(prompt_text)
            f.write("\n" + "="*80 + "\n\n")

        info("partial_cli", f"ChatML prompt logged to: {prompt_log_file}")

        # Also save the raw system prompt for comparison
        debug_log_file = Path(__file__).parent.parent / "logs" / "partial_cli_system_prompt.txt"
        with open(debug_log_file, "w") as f:
            for msg in messages:
                if msg.get("role") == "system":
                    f.write("SYSTEM PROMPT:\n")
                    f.write("-"*80 + "\n")
                    f.write(msg.get("content", ""))
                    f.write("\n" + "-"*80 + "\n")
                    break

        # Show streaming indicator
        self.display.show_streaming_indicator(True)
        self.display.update_status("Generating response...", self._calculate_context_usage(), self.token_count)

        try:
            from libs.llm_stream.api import LLMClient
            client = LLMClient(self.llm_endpoint)
            
            complete_event = threading.Event()
            response_chunks = []
            first_token = True

            # Import repetition filter
            from libs.messaging.filters.repetition_filter import RepetitionFilter
            repetition_filter = RepetitionFilter()

            def on_token(token: str, is_complete: bool):
                nonlocal first_token

                if self.stream_interrupt.is_set():
                    return

                if not is_complete:
                    response_chunks.append(token)

                    # Check for repetition less frequently for large responses
                    if len(response_chunks) % 200 == 0:  # Check every 200 tokens instead of 50
                        current_text = ''.join(response_chunks)
                        has_repetition, rep_desc = repetition_filter.check_repetition(current_text)

                        # Only stop if it's severe repetition (not just minor patterns)
                        if has_repetition and len(response_chunks) > 500:  # Only after 500+ tokens
                            warning = f"\n{Colors.YELLOW}[⚠️ Response stopped due to repetition: {rep_desc}]{Colors.RESET}"
                            print(warning)
                            response_chunks.append(warning)
                            complete_event.set()
                            return

                    # Start AI response on first token
                    if first_token:
                        print(f"{Colors.GREEN}[{datetime.now().strftime('%H:%M:%S')}] AI>{Colors.RESET} ", end="")
                        first_token = False

                    # Print token as it arrives
                    print(token, end="", flush=True)
                else:
                    # Complete - add newline
                    if response_chunks:
                        print()  # New line after response
                    complete_event.set()

            # Start streaming in background
            client.send(messages, on_token)

            # Wait for completion (increased timeout for large 65K responses)
            if not complete_event.wait(timeout=300):  # 5 minutes for large responses
                warning("partial_cli", "Response streaming timed out after 5 minutes")
                self.display.display_message("Response timed out", "error")

            response_text = ''.join(response_chunks)

            # Only process if we got a response
            if response_text.strip():
                # Parse response for tool calls and TODOs
                await self.process_response(response_text)
            else:
                warning("partial_cli", "Empty response received from LLM")

        except Exception as e:
            error("partial_cli", f"Error streaming response: {e}")
            self.display.display_message(f"Error: {e}", "error")
        finally:
            self.streaming = False
            self.display.show_streaming_indicator(False)
            self.update_status()

    async def process_response(self, response_text: str):
        """Process LLM response for tool calls and TODOs."""
        # Parse for tool calls
        try:
            parsed = parse_response(response_text, format_type='qwen')

            if parsed.has_tool_calls:
                await self.handle_tool_calls(parsed)
            else:
                # Regular text response - add to conversation
                self.conversation_manager.add_assistant_message(response_text)

                # Extract TODOs from response
                self.extract_todos(response_text)

        except Exception as e:
            error("partial_cli", f"Failed to parse response: {e}")
            # Treat as regular text
            self.conversation_manager.add_assistant_message(response_text)

    def _fix_file_paths(self, tool_args: Dict, tool_name: str) -> Dict:
        """Fix file paths to use correct project directory."""
        # Tools that use file paths
        path_params = {
            'write_file': 'file_path',
            'read_file': 'file_path',
            'replace': 'file_path',
            'delete_file': 'file_path',
            'list_directory': 'path'
        }

        if tool_name in path_params:
            param_name = path_params[tool_name]
            if param_name in tool_args:
                path = tool_args[param_name]

                # If path starts with just 'tmp/', convert to project tmp
                if path.startswith('tmp/'):
                    tool_args[param_name] = f"/home/mike/cli/{path}"
                    info("partial_cli", f"Fixed relative path: {path} -> {tool_args[param_name]}")

                # If path is /tmp/, redirect to project tmp
                elif path.startswith('/tmp/'):
                    filename = path[5:]  # Remove '/tmp/'
                    tool_args[param_name] = f"/home/mike/cli/tmp/{filename}"
                    info("partial_cli", f"Redirected /tmp path: {path} -> {tool_args[param_name]}")

        return tool_args

    async def handle_tool_calls(self, parsed: Response):
        """Handle tool calls from parsed response."""
        tool_calls = [tc.to_dict() for tc in parsed.tool_calls]
        info("partial_cli", f"Executing {len(tool_calls)} tool calls")

        # Validate tool calls
        validation_result = validate_response(
            parsed,
            tools_manager=self.tools_manager,
            level=ValidationLevel.NORMAL
        )

        if not validation_result.is_valid:
            # Show validation errors
            error_msg = self._format_validation_errors(validation_result.errors)
            self.display.display_message(f"Tool validation failed:\n{error_msg}", "error")

            # Request correction
            self.conversation_manager.add_user_message(
                f"Tool call validation failed:\n{error_msg}\nPlease correct and try again."
            )

            # Recursively process
            messages = self._prepare_messages()
            await self.stream_response(messages)
            return

        # Execute tool calls
        for tool_call in tool_calls:
            tool_name = tool_call.get("function", "")
            tool_args = tool_call.get("parameters", {})

            # Fix file paths for better usability
            tool_args = self._fix_file_paths(tool_args, tool_name)

            # Show tool execution
            self.display.display_message(f"Executing: {tool_name}", "tool")

            try:
                # Add timeout for tool execution (10 seconds default)
                result = await asyncio.wait_for(
                    self.tools_manager.execute_tool(tool_name, tool_args),
                    timeout=10.0
                )

                # Show completion
                self.display.display_message(f"Completed: {tool_name}", "success")

                # Display result summary
                result_str = json.dumps(result, indent=2)
                if len(result_str) > 500:
                    result_str = result_str[:500] + "..."
                print(f"{Colors.GRAY}Result: {result_str}{Colors.RESET}")

                # Add tool result to conversation
                formatted_result = f"<tool_response>\n<output>\n{json.dumps(result, indent=2)}\n</output>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_result
                })

            except asyncio.TimeoutError:
                self.display.display_message(f"Tool timed out: {tool_name}", "error")
                error("tools", f"Tool execution timed out: {tool_name}")

                # Add timeout error to conversation
                error_result = {
                    "error": "Tool execution timed out",
                    "tool": tool_name,
                    "timeout": "10 seconds"
                }
                formatted_result = f"<tool_response>\n<error>\n{json.dumps(error_result, indent=2)}\n</error>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_result
                })

            except Exception as e:
                self.display.display_message(f"Tool failed: {tool_name} - {e}", "error")
                error("tools", f"Tool execution failed: {tool_name}", error=str(e))

                # Add error to conversation for context
                error_result = {
                    "error": str(e),
                    "tool": tool_name,
                    "parameters": tool_args
                }
                formatted_result = f"<tool_response>\n<error>\n{json.dumps(error_result, indent=2)}\n</error>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_result
                })

        # Get final response after tool execution
        messages = self._prepare_messages()
        await self.stream_response(messages)

    def extract_todos(self, text: str):
        """Extract TODO items from response text."""
        # Simple extraction - look for numbered lists or bullet points
        lines = text.split('\n')
        new_todos = []

        for line in lines:
            line = line.strip()
            # Check for numbered lists (1., 2., etc) or bullet points
            if any(line.startswith(prefix) for prefix in ['1.', '2.', '3.', '4.', '5.', '- ', '* ', '• ']):
                # Extract the task text
                for prefix in ['1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '- ', '* ', '• ']:
                    if line.startswith(prefix):
                        task_text = line[len(prefix):].strip()
                        # Check if it looks like a task
                        if len(task_text) > 5 and not task_text.endswith('?'):
                            # Determine status based on keywords
                            status = 'pending'
                            if any(word in task_text.lower() for word in ['done', 'completed', 'finished', '✓']):
                                status = 'completed'
                            elif any(word in task_text.lower() for word in ['working', 'in progress', 'doing', '▶']):
                                status = 'in_progress'

                            # Add to TODO list if not already there
                            if not any(todo['text'] == task_text for todo in self.todo_list):
                                new_todos.append({
                                    'text': task_text,
                                    'status': status
                                })
                                self.todo_list.append({
                                    'text': task_text,
                                    'status': status
                                })
                        break

        # Display new TODOs if any were found
        if new_todos:
            self.display.display_todos(self.todo_list)

    def _format_validation_errors(self, errors: List) -> str:
        """Format validation errors for display."""
        error_lines = []
        for error in errors:
            error_lines.append(f"- {error.type.value}: {error.message}")
            if error.details:
                for key, value in error.details.items():
                    error_lines.append(f"  {key}: {value}")
        return "\n".join(error_lines)

    async def run(self):
        """Run the main application loop."""
        # Show welcome
        self.display.print_separator("=", Colors.CYAN)
        print(f"{Colors.CYAN}🚀 Partial Full CLI - Debug Version{Colors.RESET}")
        print(f"{Colors.GRAY}No curses UI - Messages print sequentially{Colors.RESET}")
        print(f"{Colors.GRAY}Type /help for commands, /exit to quit{Colors.RESET}")
        self.display.print_separator("=", Colors.CYAN)
        print()

        # Main loop
        while self.running:
            try:
                # Get user input
                user_input = input(f"{Colors.CYAN}> {Colors.RESET}").strip()

                if user_input:
                    await self.process_input(user_input)

            except KeyboardInterrupt:
                print(f"\n{Colors.YELLOW}Interrupted. Type /exit to quit.{Colors.RESET}")
            except EOFError:
                # Handle Ctrl+D
                await self.cmd_exit("")
            except Exception as e:
                error("partial_cli", f"Error: {e}")
                self.display.display_message(f"Error: {e}", "error")


async def main():
    """Main entry point."""
    app = PartialFullCLI()
    await app.run()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
