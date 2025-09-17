#!/usr/bin/env python3
"""
Full CLI application v2 with new component-based UI framework.
Supports 192K context window, message filtering, and tool execution.
"""

import sys
import json
import asyncio
import threading
import curses
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from collections import deque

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


class FullCLIv2:
    """Full-featured CLI application with component-based UI."""

    def __init__(self, stdscr):
        """Initialize the full CLI application with curses screen."""
        self.stdscr = stdscr

        # Initialize logging
        create_logger("full_cli", level=LogLevel.INFO)
        create_logger("llm_prompts", level=LogLevel.DEBUG)
        create_logger("tools", level=LogLevel.INFO)
        create_logger("context", level=LogLevel.DEBUG)

        info("full_cli", "Initializing Full CLI v2 application")

        # Load configuration
        self.config = load_config()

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
        info("full_cli", f"Loaded {len(self.available_tools)} tools")

        # Compile system prompt with custom prompt for brevity
        self.system_prompt = self._compile_system_prompt()

        # Initialize LLM endpoint
        llm_config = self.config.get("llm_server", {})
        self.llm_endpoint = LLMEndpoint(
            host=llm_config.get("host", "localhost"),
            port=llm_config.get("port", 8080),
            path=llm_config.get("endpoint", "/v1/chat/completions"),
            temperature=llm_config.get("temperature", 0.7),
            max_tokens=llm_config.get("max_tokens", 4096)
        )

        # State management
        self.streaming = False
        self.stream_interrupt = threading.Event()
        self.response_buffer = ""
        self.tool_calls_in_progress = []
        self.todo_list = []  # Track TODO items from responses
        self.token_count = 0
        self.running = True

        # Setup UI components
        self._setup_ui()

        # Commands
        self.commands = {
            'clear': self.cmd_clear,
            'help': self.cmd_help,
            'todos': self.cmd_todos,
            'context': self.cmd_context,
            'exit': self.cmd_exit,
            'quit': self.cmd_exit,
        }

    def _setup_ui(self):
        """Setup the component-based UI."""
        # Build UI with components
        self.ui = UIBuilder(self.stdscr) \
            .with_header("Full CLI v2 - AI Assistant") \
            .with_footer("ESC: Interrupt | /help: Commands | Ctrl+C: Quit") \
            .with_message_list() \
            .with_input("> ") \
            .build()

        # Setup additional windows for specialized components
        height, width = self.stdscr.getmaxyx()

        # Create windows for TODO and Tool displays (side panels)
        panel_width = min(40, width // 3)

        # TODO list on the right side
        todo_height = height // 2
        self.todo_win = curses.newwin(todo_height - 2, panel_width, 1, width - panel_width)
        self.todo_list_component = TodoList(self.todo_win)
        self.todo_list_component.title = "📋 Tasks"

        # Tool calls below TODO list
        tool_height = height - todo_height - 2
        self.tool_win = curses.newwin(tool_height, panel_width, todo_height, width - panel_width)
        self.tool_display = ToolCallDisplay(self.tool_win)

        # Adjust main message window to leave space for panels
        if self.ui.messages:
            # Resize message window to account for side panels
            self.ui.message_win = curses.newwin(
                height - 4,  # Leave space for header, input, footer
                width - panel_width - 1,  # Leave space for side panel
                1,  # Below header
                0
            )
            self.ui.messages = MessageList(self.ui.message_win)

        # Set callbacks
        self.ui.on_input = self.handle_user_input
        self.ui.on_command = self.handle_command
        self.ui.on_escape = self.handle_escape

        # Initial status
        self.update_status_with_context()

    def _compile_system_prompt(self) -> str:
        """Compile system prompt with tool definitions."""
        # Use our custom prompt
        prompt_file = Path(__file__).parent.parent / "prompts" / "full_cli_system.md"

        # Compile with tool definitions
        compiled = compile_prompt(
            system_prompt_file=str(prompt_file) if prompt_file.exists() else None,
            system_prompt="You are a helpful AI assistant. Be brief and direct." if not prompt_file.exists() else None,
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
            status = f"🔄 Streaming... | {context_display} | ESC to interrupt"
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
                self.handle_command(command)
        else:
            # Regular message - process asynchronously
            asyncio.create_task(self.process_input(text))

    def handle_command(self, command: str, args: List[str] = None):
        """Handle slash commands."""
        args = args or []
        if command in self.commands:
            # Run command asynchronously
            asyncio.create_task(self.commands[command](args))
        else:
            self.ui.add_message("System", f"Unknown command: /{command}. Type /help for available commands.", "error")

    def handle_escape(self):
        """Handle ESC key - interrupt streaming."""
        if self.streaming:
            self.stream_interrupt.set()
            info("full_cli", "User interrupted streaming")
            self.ui.add_message("System", "⚠️ Streaming interrupted", "warning")

    async def process_input(self, user_input: str) -> None:
        """Process user input and generate response."""
        if not user_input:
            return

        # Add user message to conversation and UI
        self.conversation_manager.add_user_message(user_input)
        self.ui.add_message("User", user_input, "user")

        # Check if context needs compacting
        if self._should_compact_context():
            await self.compact_context()

        # Update token count estimate
        self.token_count = sum(len(json.dumps(msg)) for msg in self.conversation_manager.get_all_messages()) // 4
        self.update_status_with_context()

        # Prepare messages for LLM
        messages = self._prepare_messages()

        # Log the prompt
        debug("llm_prompts", "Sending prompt to LLM", messages=json.dumps(messages, indent=2))

        # Stream response from LLM
        await self.stream_response(messages)

    async def cmd_clear(self, args: List[str]):
        """Clear conversation history."""
        self.conversation_manager.clear_conversation()
        self.todo_list.clear()
        self.todo_list_component.clear_todos()
        self.tool_display.tool_calls.clear()
        self.token_count = 0

        # Clear message display
        self.ui.messages.messages.clear()
        self.update_status_with_context()

        self.ui.add_message("System", "✨ Conversation history cleared. Starting fresh!", "success")

        # Redraw all components
        self.draw_all()

    async def cmd_help(self, args: List[str]):
        """Show help information."""
        help_text = """📚 Available Commands:
  /clear     - Clear conversation history
  /todos     - Show current TODO list
  /context   - Show context usage statistics
  /help      - Show this help message
  /exit      - Exit the application

⌨️  Keyboard Shortcuts:
  ESC        - Interrupt streaming response
  Ctrl+C     - Exit application
  ↑/↓        - Navigate command history
  Tab        - Switch between panels
  'd'        - Toggle detailed view (in tool panel)"""

        self.ui.add_message("Help", help_text, "info")

    async def cmd_todos(self, args: List[str]):
        """Show current TODO list."""
        if not self.todo_list:
            self.ui.add_message("System", "No active TODOs", "info")
        else:
            todo_text = "Active TODOs:\n"
            for i, todo in enumerate(self.todo_list, 1):
                status = todo.get('status', 'pending')
                text = todo.get('text', '')

                if status == 'completed':
                    symbol = "✓"
                elif status == 'in_progress':
                    symbol = "▶"
                else:
                    symbol = "○"

                todo_text += f"  {symbol} {text}\n"

            self.ui.add_message("TODOs", todo_text, "info")

    async def cmd_context(self, args: List[str]):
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

    async def cmd_exit(self, args: List[str]):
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
        """Stream response from LLM with interrupt support."""
        self.streaming = True
        self.stream_interrupt.clear()
        self.response_buffer = ""

        # Update status to show streaming
        self.update_status_with_context()

        try:
            from libs.llm_stream.api import LLMClient
            client = LLMClient(self.llm_endpoint)

            complete_event = threading.Event()
            response_chunks = []
            current_message = ""

            def on_token(token: str, is_complete: bool):
                nonlocal current_message

                if self.stream_interrupt.is_set():
                    return

                if not is_complete:
                    response_chunks.append(token)
                    current_message += token

                    # Update the streaming message in UI
                    # For efficiency, update every few tokens or on newlines
                    if '\n' in token or len(current_message) % 20 == 0:
                        # Update the last message if it's from Assistant
                        if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
                            self.ui.messages.messages[-1]['text'] = current_message
                        else:
                            self.ui.add_message("Assistant", current_message, "assistant")
                        self.draw_all()
                else:
                    # Final update
                    if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
                        self.ui.messages.messages[-1]['text'] = current_message
                    else:
                        self.ui.add_message("Assistant", current_message, "assistant")
                    self.draw_all()
                    complete_event.set()

            # Start streaming in background
            client.send(messages, on_token)

            # Wait for completion or interrupt
            while not complete_event.is_set():
                if self.stream_interrupt.wait(0.1):
                    # Interrupted by user
                    break

            response_text = ''.join(response_chunks)

            # Parse response for tool calls and TODOs
            await self.process_response(response_text)

        except Exception as e:
            error("full_cli", f"Error streaming response: {e}")
            self.ui.add_message("System", f"❌ Error: {e}", "error")
        finally:
            self.streaming = False
            self.update_status_with_context()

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
            error("full_cli", f"Failed to parse response: {e}")
            # Treat as regular text
            self.conversation_manager.add_assistant_message(response_text)

    async def handle_tool_calls(self, parsed: Response):
        """Handle tool calls from parsed response."""
        tool_calls = [tc.to_dict() for tc in parsed.tool_calls]
        info("full_cli", f"Executing {len(tool_calls)} tool calls")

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

            # Add to tool display
            self.tool_display.add_tool_call(tool_name, tool_args, "running")
            self.draw_all()

            try:
                result = await self.tools_manager.execute_tool(tool_name, tool_args)

                # Update tool display
                self.tool_display.update_tool_status(len(self.tool_display.tool_calls) - 1, "success", str(result)[:100])
                self.draw_all()

                # Add tool result to conversation
                formatted_result = f"<tool_response>\n<output>\n{json.dumps(result, indent=2)}\n</output>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_result
                })

                # Add to message display
                self.ui.add_tool_message(tool_name, tool_args, str(result)[:200], "success")

            except Exception as e:
                # Update tool display
                self.tool_display.update_tool_status(len(self.tool_display.tool_calls) - 1, "error", str(e))
                self.draw_all()

                self.ui.add_message("System", f"❌ Tool failed: {tool_name} - {e}", "error")
                error("tools", f"Tool execution failed: {tool_name}", error=str(e))

        # Get final response after tool execution
        messages = self._prepare_messages()
        await self.stream_response(messages)

    def extract_todos(self, text: str):
        """Extract TODO items from response text and update UI."""
        # Simple extraction - look for numbered lists or bullet points with TODO/task keywords
        lines = text.split('\n')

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
                                self.todo_list.append({
                                    'text': task_text,
                                    'status': status
                                })
                                # Add to UI component
                                self.todo_list_component.add_todo(task_text, status)
                        break

        # Redraw TODO component
        self.todo_list_component.draw()

    def _format_validation_errors(self, errors: List) -> str:
        """Format validation errors for display."""
        error_lines = []
        for error in errors:
            error_lines.append(f"- {error.type.value}: {error.message}")
            if error.details:
                for key, value in error.details.items():
                    error_lines.append(f"  {key}: {value}")
        return "\n".join(error_lines)

    def draw_all(self):
        """Draw all UI components."""
        self.ui.draw()
        self.todo_list_component.draw()
        self.tool_display.draw()
        self.stdscr.refresh()

    async def run(self):
        """Run the main application loop."""
        try:
            # Show welcome message
            welcome = """🚀 Welcome to Full CLI v2 - AI Assistant
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Type /help for available commands
Press ESC to interrupt streaming responses"""

            self.ui.add_message("System", welcome, "success")

            # Initial draw
            self.draw_all()

            # Main loop
            while self.running:
                # Let UI handle input
                key = self.stdscr.getch()

                if key == 27:  # ESC
                    self.handle_escape()
                elif key == 9:  # Tab - switch focus between panels
                    # Could implement panel switching here
                    pass
                elif key == ord('d'):  # Toggle detail in tool display
                    self.tool_display.toggle_mode()
                    self.tool_display.draw()
                elif not self.ui.handle_key(key):
                    # Key not handled by UI
                    if key == 3:  # Ctrl+C
                        break

                # Redraw
                self.draw_all()

                # Small delay to prevent CPU spinning
                await asyncio.sleep(0.01)

        except KeyboardInterrupt:
            info("full_cli", "Application interrupted by user")
        except Exception as e:
            error("full_cli", f"Application error: {e}")
        finally:
            self.running = False


def main(stdscr):
    """Main entry point with curses."""
    # Create and run the app
    app = FullCLIv2(stdscr)

    # Run the async event loop
    asyncio.run(app.run())


if __name__ == "__main__":
    # Run with curses wrapper
    curses.wrapper(main)