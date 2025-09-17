#!/usr/bin/env python3
"""
Full CLI application with component-based UI framework.
Supports 192K context window, message filtering, and tool execution.
"""

import sys
import os
import json
import asyncio
import threading
import curses
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from collections import deque
import time
import traceback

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
    format_messages_for_llm,
    format_messages_as_chatml
)
from libs.messaging.filters.repetition_filter import check_for_repetition
from libs.response_validator import validate_response, ValidationLevel
from libs.tools import ToolsManager

# New UI imports
from libs.ui.api import UIBuilder, create_ui
from libs.ui.base import (
    UIController,
    MessageList,
    TodoList,
    ToolCallDisplay,
    InputField,
    StatusBar,
    Colors
)


class FullCLI:
    """Full-featured CLI application with component-based UI."""

    def __init__(self, stdscr):
        """Initialize the full CLI application with curses screen."""
        self.stdscr = stdscr

        # Check for exit-on-error mode
        self.exit_on_tool_error = os.environ.get('FULL_CLI_EXIT_ON_ERROR') == '1'

        # Initialize logging
        create_logger("full_cli_fixed", level=LogLevel.INFO)
        create_logger("llm_prompts", level=LogLevel.DEBUG)
        create_logger("tools", level=LogLevel.INFO)
        create_logger("context", level=LogLevel.DEBUG)

        info("full_cli", "Initializing Full CLI application")
        if self.exit_on_tool_error:
            info("full_cli", "Exit-on-error mode enabled (-e flag)")

        # Load configuration
        self.config = load_config()

        # Initialize conversation manager with 192K context limit
        self.conversation_manager = ConversationManager()
        self.max_context_tokens = 192000  # 192K tokens
        self.max_context_chars = self.max_context_tokens * 4  # Approx 4 chars per token
        self.context_warning_threshold = 150000  # Warn at 150K tokens

        # Initialize tools manager with current working directory
        # Use the actual working directory, not the project root
        self.tools_manager = ToolsManager(
            root_dir=os.getcwd(),  # Use current working directory
            format_type='qwen'
        )

        # Get available tools
        self.available_tools = self.tools_manager.list_tools()
        info("full_cli_fixed", f"Loaded {len(self.available_tools)} tools")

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
        self.tool_calls_in_progress = []
        self.todo_list = []  # Track TODO items from responses
        self.token_count = 0
        self.running = True

        # Spinner animation states
        self.spinner_states = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.spinner_index = 0

        # Create a single asyncio event loop for the application
        self.loop = asyncio.new_event_loop()
        self.loop_thread = threading.Thread(target=self._run_event_loop, daemon=True)
        self.loop_thread.start()

        # Queue for async tasks
        self.task_queue = deque()

        # Setup UI components
        self._setup_ui()

        # Commands
        self.commands = {
            'clear': self.cmd_clear,
            'help': self.cmd_help,
            'todos': self.cmd_todos,
            'context': self.cmd_context,
            'pwd': self.cmd_pwd,
            'cd': self.cmd_cd,
            'logs': self.cmd_logs,
            'exit': self.cmd_exit,
            'quit': self.cmd_exit,
        }

    def _run_event_loop(self):
        """Run the asyncio event loop in a separate thread."""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def _setup_ui(self):
        """Setup the component-based UI."""
        try:
            # Get current date and working directory
            from datetime import datetime
            current_date = datetime.now().strftime("%Y-%m-%d")
            working_dir = os.getcwd()

            # Build UI with components - include date and path in header
            header_text = f"Full CLI Fixed - AI Assistant | {current_date} | {working_dir}"

            self.ui = UIBuilder(self.stdscr) \
                .with_header(header_text) \
                .with_footer("Ctrl+Enter: Send | Enter: New line | ESC: Interrupt | /help: Commands | Ctrl+C: Quit") \
                .with_message_list() \
                .with_multiline_input("> ", max_lines=5) \
                .build()

            # IMPORTANT: Set the UI controller to not be running since we manage our own loop
            self.ui.running = False

            # No side panels - use full width for messages
            # The UIBuilder already created the message window with full width

            # We'll still create the components but won't display them as panels
            # They're only used for tracking state
            height, width = self.stdscr.getmaxyx()

            # Create minimal TODO and tool tracking (not displayed as panels)
            # These are just for internal state management
            self.todo_list_component = None  # Will create inline display instead
            self.tool_display = None  # Will show tool calls in messages

            # Set callbacks
            self.ui.on_input = self.handle_user_input
            self.ui.on_command = self.handle_command
            self.ui.on_escape = self.handle_escape
            # Prevent UIController from handling Ctrl+C (we handle it in main loop)
            self.ui.on_quit = lambda: False  # Return False to keep running

            # Initial status
            self.update_status_with_context()

            info("full_cli_fixed", "UI setup completed successfully")
        except Exception as e:
            error("full_cli_fixed", f"Failed to setup UI: {e}")
            raise

    def _compile_system_prompt(self) -> str:
        """Compile system prompt with tool definitions and context information - FIXED."""
        # Get current date and working directory
        from datetime import datetime
        current_date = datetime.now().strftime("%Y-%m-%d")
        current_time = datetime.now().strftime("%H:%M:%S")
        weekday = datetime.now().strftime("%A")
        working_dir = os.getcwd()

        # FIX #1: Add context BEFORE compiling with tools
        context_info = f"""# Current Context
- Date: {weekday}, {current_date}
- Time: {current_time}
- Working Directory: {working_dir}
- All file paths and commands will be executed relative to the working directory

"""

        # Use the same prompt as simple_cli
        prompt_file = Path(__file__).parent.parent / "prompts" / "system_prompt.md"

        if prompt_file.exists():
            with open(prompt_file, 'r') as f:
                base_prompt = f.read()
            # Add context to the base prompt BEFORE tools
            full_prompt = context_info + base_prompt
        else:
            full_prompt = context_info + "You are a helpful AI assistant. Be brief and direct."

        # Compile with tool definitions
        compiled = compile_prompt(
            system_prompt=full_prompt,  # Use the prompt with context already added
            include_tools=True,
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

    def update_status_with_context(self):
        """Update status with context usage info."""
        context_usage = self._calculate_context_usage()
        tokens_display = f"~{self.token_count:,} tokens" if self.token_count > 0 else ""
        context_display = f"{context_usage:.1f}% context"

        # Determine color based on usage
        if context_usage > 90:
            status = f"⚠️  {context_display} | {tokens_display} | Ready"
            color = "warning"
        elif context_usage > 75:
            status = f"⚡ {context_display} | {tokens_display} | Ready"
            color = "info"
        else:
            status = f"✓ {context_display} | {tokens_display} | Ready"
            color = "success"

        if self.streaming:
            spinner = self.spinner_states[self.spinner_index % len(self.spinner_states)]
            status = f"{spinner} Streaming | {context_display} | ESC to interrupt"
            color = "info"

        self.ui.set_footer(status, color)

    def handle_user_input(self, text: str):
        """Handle user input - called by UI."""
        if text.startswith('/'):
            # Parse command
            parts = text[1:].split()
            if parts:
                command = parts[0]
                args = parts[1:]
                self.handle_command(command, args)
        else:
            # Regular message - add to task queue for async processing
            self.task_queue.append(('input', text))

        # Always redraw after handling input to ensure scrolling
        self.draw_all()

    def handle_command(self, command: str, args: List[str] = None):
        """Handle slash commands."""
        args = args or []
        if command in self.commands:
            # Add command to task queue
            self.task_queue.append(('command', (command, args)))
        else:
            self.ui.add_message("System", f"Unknown command: /{command}. Type /help for available commands.", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def handle_escape(self):
        """Handle ESC key - interrupt streaming."""
        if self.streaming:
            self.stream_interrupt.set()
            info("full_cli_fixed", "User interrupted streaming")
            self.ui.add_message("System", "⚠️ Streaming interrupted", "warning")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def process_input(self, user_input: str):
        """Process user input and generate response."""
        # Schedule the async task on the event loop
        future = asyncio.run_coroutine_threadsafe(
            self._async_process_input(user_input),
            self.loop
        )
        # Don't wait for completion here - let it run asynchronously

    async def _async_process_input(self, user_input: str):
        """Process user input and generate response."""
        if not user_input:
            return

        try:
            # Add user message to conversation and UI
            self.conversation_manager.add_user_message(user_input)
            self.ui.add_message("User", user_input, "user")
            # Ensure we scroll to bottom to see the new message
            self.ui.messages.scroll_to_bottom()
            self.draw_all()  # Ensure scrolling happens

            # Check if context needs compacting
            if self._should_compact_context():
                await self.compact_context()

            # Update token count estimate
            self.token_count = sum(len(json.dumps(msg)) for msg in self.conversation_manager.get_all_messages()) // 4
            self.update_status_with_context()

            # Prepare messages for LLM
            messages = self._prepare_messages()

            # Stream response from LLM (logging happens inside stream_response)
            await self.stream_response(messages)
        except Exception as e:
            error("full_cli_fixed", f"Error processing input: {e}")
            self.ui.add_message("System", f"❌ Error: {e}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def cmd_clear(self, args: List[str]):
        """Clear conversation history."""
        self.conversation_manager.clear_conversation()
        self.todo_list.clear()
        self.token_count = 0

        # Clear message display
        self.ui.messages.messages.clear()
        self.update_status_with_context()

        self.ui.add_message("System", "✨ Conversation history cleared. Starting fresh!", "success")
        self.ui.messages.scroll_to_bottom()

        # Redraw all components
        self.draw_all()

    def cmd_help(self, args: List[str]):
        """Show help information."""
        help_text = """📚 Available Commands:
  /clear     - Clear conversation history
  /todos     - Show current TODO list
  /context   - Show context usage statistics
  /pwd       - Show current working directory
  /cd <path> - Change working directory
  /logs      - Show log file locations
  /help      - Show this help message
  /exit      - Exit the application

⌨️  Keyboard Shortcuts:
  Ctrl+Enter - Send message (Ctrl+J also works)
  Enter      - New line (multiline support)
  ESC        - Interrupt streaming response
  Ctrl+C     - Exit application
  Ctrl+U     - Clear current line
  Ctrl+W     - Delete word backward
  ↑/↓        - Navigate within multiline input
  Tab        - Insert spaces (indent)

📝 Multiline & Paste Support:
  • Type multiple lines, press Enter for new lines
  • Paste multi-line text directly into input
  • Use Ctrl+Enter to send your message"""

        self.ui.add_message("Help", help_text, "info")
        self.ui.messages.scroll_to_bottom()
        self.draw_all()

    def cmd_todos(self, args: List[str]):
        """Show current TODO list."""
        if not self.todo_list:
            self.ui.add_message("System", "No active TODOs. The AI can use the todo_write tool to create tasks.", "info")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()
        else:
            todo_text = "Active TODOs (from todo_write tool):\n"
            for i, todo in enumerate(self.todo_list, 1):
                status = todo.get('status', 'pending')
                text = todo.get('text', '')

                if status == 'completed':
                    symbol = "✓"
                elif status == 'in_progress':
                    symbol = "▶"
                else:
                    symbol = "○"

                todo_text += f"  {i}. {symbol} {text}\n"

            self.ui.add_message("TODOs", todo_text, "info")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def cmd_context(self, args: List[str]):
        """Show context usage statistics."""
        usage = self._calculate_context_usage()
        total_msgs = len(self.conversation_manager.get_all_messages())

        stats = f"""📊 Context Statistics:
  Usage: {usage:.1f}% of 192K tokens
  Messages: {total_msgs}
  Estimated tokens: ~{self.token_count:,}
  Warning threshold: 150K tokens ({(self.context_warning_threshold/self.max_context_tokens)*100:.0f}%)
  Auto-compact at: 80% usage"""

        color = "warning" if usage > 75 else "info"
        self.ui.add_message("Context", stats, color)
        self.ui.messages.scroll_to_bottom()
        self.draw_all()

    def cmd_cd(self, args: List[str]):
        """Change working directory."""
        if not args:
            # No argument - go to home directory
            target_dir = os.path.expanduser("~")
        else:
            # Join all args in case path has spaces
            target_dir = " ".join(args)
            target_dir = os.path.expanduser(target_dir)  # Expand ~ if present

        try:
            # Make path absolute if relative
            if not os.path.isabs(target_dir):
                target_dir = os.path.join(os.getcwd(), target_dir)

            # Change directory
            os.chdir(target_dir)
            new_dir = os.getcwd()

            # Update tools manager root directory
            self.tools_manager.root_dir = new_dir
            info("full_cli_fixed", f"Changed working directory to: {new_dir}")

            # Update system prompt with new directory
            self.system_prompt = self._compile_system_prompt()

            self.ui.add_message("System", f"📁 Changed directory to: {new_dir}", "success")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

        except FileNotFoundError:
            self.ui.add_message("System", f"❌ Directory not found: {target_dir}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()
        except PermissionError:
            self.ui.add_message("System", f"❌ Permission denied: {target_dir}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()
        except Exception as e:
            self.ui.add_message("System", f"❌ Failed to change directory: {e}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def cmd_pwd(self, args: List[str]):
        """Show current working directory."""
        working_dir = os.getcwd()
        from datetime import datetime
        current_date = datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")

        # Update tools manager root dir if it changed
        if self.tools_manager.root_dir != working_dir:
            info("full_cli_fixed", f"Working directory changed from {self.tools_manager.root_dir} to {working_dir}")
            self.tools_manager.root_dir = working_dir

        info_text = f"""📁 Working Directory:
  Path: {working_dir}
  Date: {current_date}

Note: All file operations and tool executions are relative to this directory."""

        self.ui.add_message("System", info_text, "info")
        self.ui.messages.scroll_to_bottom()
        self.draw_all()

    def cmd_logs(self, args: List[str]):
        """Show log file locations."""
        log_dir = Path(__file__).parent.parent / "logs"

        info_text = f"""📄 Log Files:

Main Logs:
  • full_cli_fixed.log - Application logs
  • llm_prompts.log - Debug-level prompt logs
  • llm_prompts_full.json - Complete prompts with formatting
  • tools.log - Tool execution logs

Location: {log_dir}

To view the latest prompt sent to LLM:
  tail -100 {log_dir}/llm_prompts_full.json

To follow logs in real-time:
  tail -f {log_dir}/full_cli_fixed.log"""

        self.ui.add_message("System", info_text, "info")
        self.ui.messages.scroll_to_bottom()
        self.draw_all()

    def cmd_exit(self, args: List[str]):
        """Exit the application."""
        self.running = False

    async def compact_context(self):
        """Compact conversation context to fit within limits."""
        info("context", "Compacting conversation context")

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

        self.ui.add_message("System", "♻️ Context compacted to maintain performance", "warning")
        self.ui.messages.scroll_to_bottom()
        self.draw_all()

    def _prepare_messages(self) -> List[Dict[str, Any]]:
        """Prepare messages for LLM including system prompt."""
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]

        # Add conversation history
        for msg in self.conversation_manager.get_all_messages():
            if msg["role"] != "system":
                messages.append(msg)

        return messages

    async def stream_response(self, messages: List[Dict[str, Any]]):
        """Stream response from LLM with interrupt support - FIXED."""
        self.streaming = True
        self.stream_interrupt.clear()
        self.response_buffer = ""
        self.spinner_index = 0  # Reset spinner at start of streaming

        # Format messages as ChatML for Qwen
        prompt_text = format_messages_as_chatml(messages)

        # Log the full prompt being sent to LLM
        info("full_cli_fixed", f"Sending ChatML prompt to LLM with {len(messages)} messages")

        # Save to text file for easy viewing
        prompt_log_file = Path(__file__).parent.parent / "logs" / "llm_prompts_full.txt"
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

        info("full_cli_fixed", f"ChatML prompt logged to: {prompt_log_file}")

        # Also save the raw system prompt for comparison
        debug_log_file = Path(__file__).parent.parent / "logs" / "full_cli_fixed_system_prompt.txt"
        with open(debug_log_file, "w") as f:
            for msg in messages:
                if msg.get("role") == "system":
                    f.write("SYSTEM PROMPT:\n")
                    f.write("-"*80 + "\n")
                    f.write(msg.get("content", ""))
                    f.write("\n" + "-"*80 + "\n")
                    break

        # Update status to show streaming
        self.update_status_with_context()

        try:
            from libs.llm_stream.api import LLMClient
            client = LLMClient(self.llm_endpoint)

            complete_event = threading.Event()
            response_chunks = []
            first_token = True

            def on_token(token: str, is_complete: bool):
                nonlocal first_token

                if self.stream_interrupt.is_set():
                    return

                if not is_complete:
                    # FIX #2: Simply accumulate tokens without complex UI manipulation
                    response_chunks.append(token)

                    # Update spinner animation for each token
                    self.spinner_index += 1
                    self.update_status_with_context()

                    # Check for repetition less frequently for large responses
                    if len(response_chunks) % 200 == 0:  # Check every 200 tokens instead of every token
                        current_text = ''.join(response_chunks)
                        has_repetition, rep_desc = check_for_repetition(current_text)

                        # Only stop if it's severe repetition after significant content
                        if has_repetition and len(response_chunks) > 500:
                            # Stop streaming if repetition detected
                            warning = f"\n\n[⚠️ Response stopped due to repetition: {rep_desc}]"
                            response_chunks.append(warning)

                            # Update UI with warning
                            if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
                                self.ui.messages.messages[-1]['text'] = current_text + warning
                                self.ui.messages.scroll_to_bottom()
                                self.draw_all()

                            # Signal completion
                            complete_event.set()
                            info("full_cli_fixed", f"Repetition detected, stopping stream: {rep_desc}")
                            return

                    # Create or update assistant message more simply
                    if first_token:
                        self.ui.add_message("Assistant", token, "assistant")
                        first_token = False
                        # Ensure we scroll to bottom and draw for the first token
                        self.ui.messages.scroll_to_bottom()
                        self.draw_all()
                    else:
                        # Update the message by appending to the last message's text
                        if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
                            # Append token to the existing message
                            self.ui.messages.messages[-1]['text'] += token
                            # Update display more frequently for better scrolling
                            # Draw after every newline or every 5 tokens (instead of 10)
                            if '\n' in token or len(response_chunks) % 5 == 0:
                                self.ui.messages.scroll_to_bottom()
                                self.draw_all()
                            # Also ensure we draw when we have accumulated significant text
                            elif len(self.ui.messages.messages[-1]['text']) % 100 == 0:
                                self.ui.messages.scroll_to_bottom()
                                self.draw_all()
                else:
                    # Final update
                    full_response = ''.join(response_chunks)
                    if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
                        self.ui.messages.messages[-1]['text'] = full_response
                        self.ui.messages.scroll_to_bottom()
                    self.draw_all()
                    complete_event.set()

            # Start streaming in background
            client.send(messages, on_token)

            # Wait for completion or interrupt (with timeout for large responses)
            start_time = time.time()
            while not complete_event.is_set():
                if self.stream_interrupt.wait(0.1):
                    # Interrupted by user
                    break

                # Check for timeout (5 minutes for 65K responses)
                if time.time() - start_time > 300:
                    warning("full_cli", "Response streaming timed out after 5 minutes")
                    self.ui.add_message("System", "⚠️ Response timed out after 5 minutes", "warning")
                    self.ui.messages.scroll_to_bottom()
                    self.draw_all()
                    break

            response_text = ''.join(response_chunks)

            # Parse response for tool calls and TODOs
            await self.process_response(response_text)

        except Exception as e:
            error("full_cli_fixed", f"Error streaming response: {e}")
            self.ui.add_message("System", f"❌ Error: {e}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()
        finally:
            self.streaming = False
            self.update_status_with_context()

    async def process_response(self, response_text: str):
        """Process LLM response for tool calls - SIMPLIFIED."""
        # Parse for tool calls
        try:
            # Import the exception type
            from libs.response_parser.parsers.qwen_parser import MalformedToolCallError

            # Add debug logging
            info("full_cli_fixed", "Starting response parsing...")

            parsed = parse_response(response_text, format_type='qwen')

            info("full_cli_fixed", f"Parsing complete. Has tool calls: {parsed.has_tool_calls}")

            if parsed.has_tool_calls:
                info("full_cli_fixed", f"Found {len(parsed.tool_calls)} tool calls")
                await self.handle_tool_calls(parsed)
            else:
                # Just treat as regular text response
                self.conversation_manager.add_assistant_message(response_text)

        except MalformedToolCallError as e:
            # Handle malformed tool calls
            error("full_cli_fixed", f"Malformed tool call detected: {e}")
            self.ui.add_message("System", f"⚠️ Malformed tool call detected. Attempted fixes: {', '.join(e.attempted_fixes)}", "warning")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

            # Check if we should exit on error
            if self.exit_on_tool_error:
                error("full_cli_fixed", "Exiting due to malformed tool call (-e flag set)")
                self.ui.add_message("System", "🛑 Stopping execution due to malformed tool call (exit-on-error mode)", "error")
                self.ui.messages.scroll_to_bottom()
                self.draw_all()
                self.running = False
                return

            # Add error message to conversation to prompt correction
            self.conversation_manager.add_user_message(
                "Your tool call appears to be malformed. Please ensure you use the correct format:\n"
                "<tool_call>\n"
                '{"function": "tool_name", "parameters": {"param1": "value1"}}\n'
                "</tool_call>"
            )

            # Get a corrected response
            messages = self._prepare_messages()
            await self.stream_response(messages)

        except Exception as e:
            # Log the full exception details for debugging
            import traceback
            error("full_cli_fixed", f"Failed to parse response: {e}")
            error("full_cli_fixed", f"Exception type: {type(e).__name__}")
            error("full_cli_fixed", f"Traceback:\n{traceback.format_exc()}")
            # Treat as regular text
            self.conversation_manager.add_assistant_message(response_text)

    async def handle_tool_calls(self, parsed: Response):
        """Handle tool calls from parsed response."""
        tool_calls = [tc.to_dict() for tc in parsed.tool_calls]
        info("full_cli_fixed", f"Executing {len(tool_calls)} tool calls")

        # Show what tools are about to be executed
        if tool_calls:
            tools_summary = "🛠️ Detected tool calls:\n"
            for tc in tool_calls:
                tool_name = tc.get("function", "unknown")
                tools_summary += f"  • {tool_name}\n"
            self.ui.add_message("System", tools_summary.strip(), "info")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

        # Validate tool calls
        validation_result = validate_response(
            parsed,
            tools_manager=self.tools_manager,
            level=ValidationLevel.NORMAL
        )

        if not validation_result.is_valid:
            # Show validation errors
            error_msg = self._format_validation_errors(validation_result.errors)
            self.ui.add_message("System", f"❌ Tool validation failed:\n{error_msg}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

            # Check if we should exit on error
            if self.exit_on_tool_error:
                error("full_cli_fixed", "Exiting due to tool validation error (-e flag set)")
                self.ui.add_message("System", "🛑 Stopping execution due to tool validation error (exit-on-error mode)", "error")
                self.ui.messages.scroll_to_bottom()
                self.draw_all()
                self.running = False
                return

            # Request correction
            self.conversation_manager.add_user_message(
                f"Tool call validation failed:\n{error_msg}\nPlease correct and try again."
            )

            # Recursively process
            messages = self._prepare_messages()
            await self.stream_response(messages)
            return

        # Execute tool calls
        for i, tool_call in enumerate(tool_calls):
            tool_name = tool_call.get("function", "")
            tool_args = tool_call.get("parameters", {})

            # Show tool execution in messages with parameters
            params_str = json.dumps(tool_args, indent=2) if tool_args else "No parameters"
            self.ui.add_message("System", f"🔧 Executing tool: {tool_name}\nParameters:\n{params_str}", "info")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

            try:
                result = await self.tools_manager.execute_tool(tool_name, tool_args)

                # Show success in messages
                self.ui.add_message("System", f"✅ Tool {tool_name} completed", "success")
                self.ui.messages.scroll_to_bottom()
                self.draw_all()

                # Special handling for todo_write tool
                if tool_name == "todo_write":
                    self.update_todo_panel(tool_args.get('todos', []))

                # Add tool result to conversation
                formatted_result = f"<tool_response>\n<output>\n{json.dumps(result, indent=2)}\n</output>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_result
                })

                # Format the tool result for display
                if isinstance(result, dict):
                    # Pretty format dictionary results
                    result_display = json.dumps(result, indent=2)
                elif isinstance(result, list):
                    # Pretty format list results
                    result_display = json.dumps(result, indent=2)
                elif isinstance(result, str):
                    # For string results, check if it's JSON
                    try:
                        parsed = json.loads(result)
                        result_display = json.dumps(parsed, indent=2)
                    except:
                        # Plain string - display as is
                        result_display = result
                else:
                    # Other types - convert to string
                    result_display = str(result)

                # Truncate very long results but show more than before (1000 chars instead of 200)
                if len(result_display) > 1000:
                    # Show first 900 chars and indicate truncation
                    lines = result_display[:900].split('\n')
                    # Try to end at a complete line
                    if len(lines) > 1:
                        result_display = '\n'.join(lines[:-1]) + f"\n... [truncated, showing first {len('\n'.join(lines[:-1]))} of {len(result_display)} chars]"
                    else:
                        result_display = result_display[:900] + f"\n... [truncated, showing first 900 of {len(result_display)} chars]"

                # Add full tool response to message display
                self.ui.add_message("Tool Response", f"📤 {tool_name} returned:\n{result_display}", "success")
                self.ui.messages.scroll_to_bottom()
                self.draw_all()

            except Exception as e:
                # Show detailed error information
                error_details = f"❌ Tool failed: {tool_name}\nError: {str(e)}\nParameters: {json.dumps(tool_args, indent=2) if tool_args else 'None'}"
                self.ui.add_message("System", error_details, "error")
                self.ui.messages.scroll_to_bottom()
                self.draw_all()
                error("tools", f"Tool execution failed: {tool_name}", error=str(e))

                # Check if we should exit on error
                if self.exit_on_tool_error:
                    error("full_cli_fixed", f"Exiting due to tool execution error: {tool_name} (-e flag set)")
                    self.ui.add_message("System", f"🛑 Stopping execution due to tool failure: {tool_name} (exit-on-error mode)", "error")
                    self.ui.messages.scroll_to_bottom()
                    self.draw_all()
                    self.running = False
                    return

                # Add error to conversation so LLM knows what happened
                error_result = {"error": str(e), "tool": tool_name, "parameters": tool_args}
                formatted_error = f"<tool_response>\n<error>\n{json.dumps(error_result, indent=2)}\n</error>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_error
                })

        # After tool execution, let the LLM provide a final response
        # This helps the LLM summarize what it did with the tools
        messages = self._prepare_messages()
        await self.stream_response(messages)

    def update_todo_panel(self, todos: List[Dict[str, Any]]):
        """Update the TODO list from todo_write tool."""
        # Clear existing todos
        self.todo_list.clear()

        # Add new todos from tool call
        for todo in todos:
            # The todo_write tool provides: content, status, id
            text = todo.get('content', '')
            status = todo.get('status', 'pending')

            if text:
                self.todo_list.append({
                    'text': text,
                    'status': status,
                    'id': todo.get('id', '')
                })

        # Show updated TODO list in messages
        if self.todo_list:
            todo_text = "📋 Updated TODO List:\n"
            for i, todo in enumerate(self.todo_list, 1):
                status = todo.get('status', 'pending')
                text = todo.get('text', '')

                if status == 'completed':
                    symbol = "✓"
                elif status == 'in_progress':
                    symbol = "▶"
                else:
                    symbol = "○"

                todo_text += f"  {i}. {symbol} {text}\n"

            self.ui.add_message("System", todo_text.strip(), "info")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

        info("full_cli_fixed", f"Updated TODO list with {len(todos)} items")

    def _format_validation_errors(self, errors: List) -> str:
        """Format validation errors for display."""
        error_lines = []
        for error in errors:
            # Handle different error object structures
            if hasattr(error, 'error_type'):
                # ValidationError from response_validator
                error_type = error.error_type.value if hasattr(error.error_type, 'value') else str(error.error_type)
                error_lines.append(f"- {error_type}: {error.message}")
                if hasattr(error, 'param_name') and error.param_name:
                    error_lines.append(f"  Parameter: {error.param_name}")
                if hasattr(error, 'expected') and error.expected:
                    error_lines.append(f"  Expected: {error.expected}")
                if hasattr(error, 'actual') and error.actual:
                    error_lines.append(f"  Actual: {error.actual}")
            elif hasattr(error, 'type'):
                # Legacy format
                error_lines.append(f"- {error.type}: {error.message}")
                if hasattr(error, 'details') and error.details:
                    for key, value in error.details.items():
                        error_lines.append(f"  {key}: {value}")
            else:
                # Fallback for unknown error format
                error_lines.append(f"- {str(error)}")
        return "\n".join(error_lines)

    def draw_all(self):
        """Draw all UI components."""
        try:
            self.ui.draw()
            self.stdscr.refresh()
        except curses.error as e:
            # Ignore curses errors during drawing
            pass

    def cleanup(self):
        """Cleanup resources."""
        self.running = False
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
        if self.loop_thread and self.loop_thread.is_alive():
            self.loop_thread.join(timeout=2)

    def run(self):
        """Run the main application loop (synchronous)."""
        try:
            # Show welcome message with context info
            from datetime import datetime
            current_date = datetime.now().strftime("%A, %B %d, %Y")
            working_dir = os.getcwd()

            mode_info = "🛑 Exit-on-error mode enabled (-e flag)" if self.exit_on_tool_error else "✅ Normal mode"

            welcome = f"""🚀 Welcome to Full CLI Fixed - AI Assistant
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📅 Date: {current_date}
📁 Working Directory: {working_dir}
⚙️  Mode: {mode_info}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✨ New Features:
  • Multiline input support (Enter for new line)
  • Paste support for multi-line text
  • Ctrl+Enter to send messages

Type /help for available commands
Press ESC to interrupt streaming responses"""

            self.ui.add_message("System", welcome, "success")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()  # Draw after adding welcome message

            # Initial draw
            self.draw_all()

            # Set non-blocking input
            self.stdscr.nodelay(True)

            # Main loop
            while self.running:
                try:
                    # Process any queued tasks
                    while self.task_queue:
                        task_type, data = self.task_queue.popleft()

                        if task_type == 'input':
                            # Process user input asynchronously
                            self.process_input(data)
                        elif task_type == 'command':
                            command, args = data
                            if command in self.commands:
                                self.commands[command](args)

                    # Try to get a key (non-blocking)
                    try:
                        key = self.stdscr.getch()

                        if key != -1:  # -1 means no key was pressed
                            # Let UI handle the key first
                            key_handled = self.ui.handle_key(key)

                            # Only process special keys if UI didn't handle them
                            if not key_handled:
                                if key == 27:  # ESC
                                    self.handle_escape()
                                elif key == 9:  # Tab - switch focus between panels
                                    # Could implement panel switching here
                                    pass
                                elif key == 3:  # Ctrl+C
                                    info("full_cli_fixed", "Ctrl+C pressed, exiting")
                                    break
                                # Removed 'd' key handling - it was interfering with typing

                            # Redraw after key handling
                            self.draw_all()
                    except curses.error:
                        # Ignore curses errors
                        pass

                    # Small delay to prevent CPU spinning
                    time.sleep(0.01)

                except Exception as e:
                    error("full_cli_fixed", f"Error in main loop: {e}")
                    # Continue running even if there's an error

        except KeyboardInterrupt:
            info("full_cli_fixed", "Application interrupted by user")
        except Exception as e:
            error("full_cli_fixed", f"Application error: {e}")
            import traceback
            error("full_cli_fixed", f"Traceback:\n{traceback.format_exc()}")
        finally:
            self.cleanup()


def main(stdscr):
    """Main entry point with curses."""
    try:
        # Create and run the app
        app = FullCLI(stdscr)
        app.run()
    except Exception as e:
        # Log the error
        import traceback
        with open("/tmp/full_cli_fixed_error.log", "w") as f:
            f.write(f"Error: {e}\n")
            f.write(traceback.format_exc())
        raise


if __name__ == "__main__":
    import os
    import argparse

    # Parse command-line arguments
    parser = argparse.ArgumentParser(description='Full CLI - AI Assistant')
    parser.add_argument('-e', '--exit-on-error', action='store_true',
                        help='Exit on tool call errors (useful for debugging)')
    parser.add_argument('--debug', action='store_true',
                        help='Run in debug mode without curses')
    args = parser.parse_args()

    # Store exit-on-error flag in environment for the app to access
    if args.exit_on_error:
        os.environ['FULL_CLI_EXIT_ON_ERROR'] = '1'

    # Check for debug mode
    if args.debug or os.environ.get('DEBUG_CLI') == '1':
        # Debug mode - run without curses wrapper to see errors
        print("=== DEBUG MODE ===")
        print("Running without curses to see all errors...")

        class FakeScreen:
            """Fake screen object for debugging"""
            def getmaxyx(self):
                return (24, 80)
            def clear(self):
                pass
            def refresh(self):
                pass
            def keypad(self, enable):
                pass
            def nodelay(self, enable):
                pass
            def getch(self):
                import time
                time.sleep(0.1)
                return -1  # No key pressed
            def addstr(self, *args, **kwargs):
                pass

        try:
            import traceback
            fake_screen = FakeScreen()
            app = FullCLI(fake_screen)
            print("FullCLI created successfully")
            app.run()
        except Exception as e:
            print(f"\n=== ERROR OCCURRED ===")
            print(f"Error: {e}")
            print(f"\n=== FULL TRACEBACK ===")
            traceback.print_exc()
            print(f"\n=== END DEBUG ===")
    else:
        # Normal mode with curses
        curses.wrapper(main)