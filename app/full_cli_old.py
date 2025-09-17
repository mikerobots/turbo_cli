#!/usr/bin/env python3
"""
Full CLI application with UI framework, context management, and TODO visualization.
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
from libs.ui import UIController, UIConfig, MessageType, StatusType, UIEventHandler


class FullCLIEventHandler(UIEventHandler):
    """Event handler for the full CLI application."""

    def __init__(self, app):
        self.app = app

    def on_user_input(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        """Handle user input submission."""
        # Queue the input for async processing
        self.app.input_queue.put_nowait(('input', text))

    def on_command(self, command: str, args: List[str]):
        """Handle slash commands."""
        self.app.input_queue.put_nowait(('command', (command, args)))

    def on_cancel(self):
        """Handle cancel/escape action - interrupt streaming."""
        if self.app.streaming:
            self.app.stream_interrupt.set()
            info("full_cli", "User interrupted streaming")

    def on_error(self, error: Exception):
        """Handle errors."""
        error("full_cli", f"UI error: {error}")
        self.app.ui.display_message(f"Error: {error}", MessageType.ERROR)


class FullCLI:
    """Full-featured CLI application with UI and advanced features."""

    def __init__(self):
        """Initialize the full CLI application."""
        # Initialize logging
        create_logger("full_cli", level=LogLevel.INFO)
        create_logger("llm_prompts", level=LogLevel.DEBUG)
        create_logger("tools", level=LogLevel.INFO)
        create_logger("context", level=LogLevel.DEBUG)

        info("full_cli", "Initializing Full CLI application")

        # Load configuration
        self.config = load_config()

        # Input queue for async processing
        self.input_queue = asyncio.Queue()

        # Initialize UI configuration
        ui_config = UIConfig(
            title="Full CLI - AI Assistant",
            show_timestamps=False,
            show_status=True,
            command_prefix="/",
            history_size=100,
            status_messages={
                StatusType.IDLE: "Ready • /help for commands • ESC to interrupt",
                StatusType.THINKING: "AI is thinking...",
                StatusType.GENERATING: "AI is streaming response... • ESC to interrupt",
                StatusType.ERROR: "Error occurred • Ready for new message",
                StatusType.SUCCESS: "Ready"
            }
        )

        # Initialize UI with event handler
        self.event_handler = FullCLIEventHandler(self)
        self.ui = UIController(config=ui_config, event_handler=self.event_handler)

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

        # Commands
        self.commands = {
            'clear': self.cmd_clear,
            'help': self.cmd_help,
            'todos': self.cmd_todos,
            'context': self.cmd_context,
            'exit': self.cmd_exit,
            'quit': self.cmd_exit,
        }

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
            status = f"⚠️  {context_display} | {tokens_display}"
        elif context_usage > 75:
            status = f"⚡ {context_display} | {tokens_display}"
        else:
            status = f"✓ {context_display} | {tokens_display}"

        if self.streaming:
            self.ui.update_status(StatusType.GENERATING, status)
        else:
            self.ui.update_status(StatusType.IDLE, status)

    def display_todos(self):
        """Display current TODO list."""
        if not self.todo_list:
            return

        todo_text = "\n📋 Active TODOs:\n"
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

        self.ui.display_message(todo_text, MessageType.INFO)

    async def process_input(self, user_input: str) -> None:
        """Process user input and generate response."""
        if not user_input:
            return

        # Add user message to conversation
        self.conversation_manager.add_user_message(user_input)
        self.ui.display_user_message(user_input)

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

    async def handle_command(self, command: str, args: List[str]):
        """Handle slash commands."""
        if command in self.commands:
            await self.commands[command](args)
        else:
            self.ui.display_message(f"Unknown command: /{command}. Type /help for available commands.", MessageType.ERROR)

    async def cmd_clear(self, args: List[str]):
        """Clear conversation history."""
        self.conversation_manager.clear_conversation()
        self.todo_list.clear()
        self.token_count = 0

        self.ui.clear_screen()
        self.update_status_with_context()

        self.ui.display_message("✨ Conversation history cleared. Starting fresh!", MessageType.SUCCESS)

    async def cmd_help(self, args: List[str]):
        """Show help information."""
        help_text = """
📚 Available Commands:
  /clear     - Clear conversation history
  /todos     - Show current TODO list
  /context   - Show context usage statistics
  /help      - Show this help message
  /exit      - Exit the application

⌨️  Keyboard Shortcuts:
  ESC        - Interrupt streaming response
  Ctrl+C     - Exit application
  ↑/↓        - Navigate command history
  Ctrl+U     - Clear current input
  Ctrl+A/E   - Jump to beginning/end of line
"""
        self.ui.display_message(help_text, MessageType.INFO)

    async def cmd_todos(self, args: List[str]):
        """Show current TODO list."""
        if not self.todo_list:
            self.ui.display_message("No active TODOs", MessageType.INFO)
        else:
            self.display_todos()

    async def cmd_context(self, args: List[str]):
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
        msg_type = MessageType.WARNING if usage > 75 else MessageType.INFO
        self.ui.display_message(stats, msg_type)

    async def cmd_exit(self, args: List[str]):
        """Exit the application."""
        self.ui.stop()
        sys.exit(0)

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

        self.ui.display_message("♻️  Context compacted to maintain performance", MessageType.WARNING)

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
        self.ui.show_generating_indicator()

        try:
            from libs.llm_stream.api import LLMClient
            client = LLMClient(self.llm_endpoint)

            complete_event = threading.Event()
            response_chunks = []
            current_line = ""

            def on_token(token: str, is_complete: bool):
                nonlocal current_line

                if self.stream_interrupt.is_set():
                    return

                if not is_complete:
                    response_chunks.append(token)
                    current_line += token

                    # Check for newlines to display complete lines
                    if '\n' in current_line:
                        lines = current_line.split('\n')
                        for line in lines[:-1]:
                            if line.strip():
                                self.ui.stream_assistant_message(line + '\n')
                        current_line = lines[-1]
                    elif len(current_line) > 80:  # Break long lines
                        self.ui.stream_assistant_message(current_line)
                        current_line = ""
                else:
                    # Display any remaining text
                    if current_line.strip():
                        self.ui.stream_assistant_message(current_line)
                    complete_event.set()

            # Start streaming in background
            client.send(messages, on_token)

            # Wait for completion or interrupt
            while not complete_event.is_set():
                if self.stream_interrupt.wait(0.1):
                    # Interrupted by user
                    self.ui.display_message("\n⚠️  Streaming interrupted by user", MessageType.WARNING)
                    break

            response_text = ''.join(response_chunks)

            # Parse response for tool calls and TODOs
            await self.process_response(response_text)

        except Exception as e:
            error("full_cli", f"Error streaming response: {e}")
            self.ui.display_message(f"❌ Error: {e}", MessageType.ERROR)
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
            self.ui.display_message(f"❌ Tool validation failed:\n{error_msg}", MessageType.ERROR)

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

            # Show tool execution
            self.ui.display_message(f"⚡ Executing tool: {tool_name}", MessageType.INFO)

            try:
                result = await self.tools_manager.execute_tool(tool_name, tool_args)

                # Show completion
                self.ui.display_message(f"✅ Tool completed: {tool_name}", MessageType.SUCCESS)

                # Add tool result to conversation
                formatted_result = f"<tool_response>\n<output>\n{json.dumps(result, indent=2)}\n</output>\n</tool_response>"
                self.conversation_manager.messages.append({
                    "role": "user",
                    "content": formatted_result
                })

            except Exception as e:
                self.ui.display_message(f"❌ Tool failed: {tool_name} - {e}", MessageType.ERROR)
                error("tools", f"Tool execution failed: {tool_name}", error=str(e))

        # Get final response after tool execution
        messages = self._prepare_messages()
        await self.stream_response(messages)

    def extract_todos(self, text: str):
        """Extract TODO items from response text."""
        # Simple extraction - look for numbered lists or bullet points with TODO/task keywords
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
            self.display_todos()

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
        try:
            # Start the UI
            self.ui.start()

            # Show welcome message
            welcome = """
🚀 Welcome to Full CLI - AI Assistant
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Type /help for available commands
Press ESC to interrupt streaming responses
"""
            self.ui.display_message(welcome, MessageType.SUCCESS)

            # Process input queue
            while True:
                try:
                    # Check for queued input with timeout
                    event_type, data = await asyncio.wait_for(
                        self.input_queue.get(),
                        timeout=0.1
                    )

                    if event_type == 'input':
                        await self.process_input(data)
                    elif event_type == 'command':
                        command, args = data
                        await self.handle_command(command, args)

                except asyncio.TimeoutError:
                    # No input, continue loop
                    continue
                except Exception as e:
                    error("full_cli", f"Error processing queue: {e}")
                    self.ui.display_message(f"Error: {e}", MessageType.ERROR)

        except KeyboardInterrupt:
            info("full_cli", "Application interrupted by user")
        except Exception as e:
            error("full_cli", f"Application error: {e}")
        finally:
            self.ui.stop()


async def main():
    """Main entry point."""
    app = FullCLI()
    await app.run()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())