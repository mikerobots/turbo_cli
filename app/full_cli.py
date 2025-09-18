#!/usr/bin/env python3
"""
Full CLI application with component-based UI framework - REFACTORED.
Supports 192K context window, message filtering, and tool execution.
"""

import sys
import os
import json
import asyncio
import threading
import curses
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
from collections import deque
import time
import traceback

# Add parent directory to path to import libs
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import Response
from libs.logging_manager import create_logger, info, error, debug, warning, LogLevel
from libs.system_prompt import compile_with_context
from libs.config_manager import load_config
from libs.llm_stream import LLMEndpoint, LLMClient
from libs.messaging import ConversationManager, format_messages_as_chatml
from libs.messaging.filters.repetition_filter import check_for_repetition
from libs.tools import ToolsManager

# Session management
from libs.session import create_session, TodoStatus

# Command framework
from libs.commands import create_command_manager, CommandContext, CommandStatus

# UI imports
from libs.ui.api import UIBuilder
from libs.ui.widgets import (
    Spinner as SpinnerWidget,
    ContextDisplay,
    WelcomeMessage,
    SymbolSets,
)

# Import our new refactored components
from .cli_config import AppConfig
from .tool_execution_manager import ToolExecutionManager

# Import new clean architecture components
from .llm_streaming_service import LLMStreamingService
from .ui_streaming_coordinator import UIStreamingCoordinator
from .streaming_integration import StreamingIntegration


class FullCLI:
    """Full-featured CLI application with component-based UI - REFACTORED."""

    def __init__(self, stdscr):
        """Initialize the full CLI application with curses screen."""
        self.stdscr = stdscr

        # Load configuration
        self.app_config = AppConfig()

        # Check for exit-on-error mode
        self.exit_on_tool_error = os.environ.get(
            self.app_config.tools.EXIT_ON_ERROR_ENV_VAR
        ) == '1'

        # Initialize logging
        self._initialize_logging()

        info("full_cli", "Initializing Full CLI application (refactored)")
        if self.exit_on_tool_error:
            info("full_cli", "Exit-on-error mode enabled (-e flag)")

        # Load user configuration
        self.config = load_config()

        # Prompt mode management - MUST be before _initialize_core_components
        prompt_config = self.config.get("prompt_modes", {})
        self.prompt_modes = prompt_config.get("modes", {})
        self.current_mode = prompt_config.get("default", "chat")

        # Initialize core components
        self._initialize_core_components()

        # Initialize LLM endpoint
        self._initialize_llm_endpoint()

        # State management
        self.streaming = False
        self.running = True

        # Spinner for animation
        self.spinner = SpinnerWidget(style=self.app_config.display.SPINNER_STYLE)

        # Persistent ContextDisplay widget
        self.context_display = None

        # Create asyncio event loop
        self.loop = asyncio.new_event_loop()
        self.loop_thread = threading.Thread(target=self._run_event_loop, daemon=True)
        self.loop_thread.start()

        # Queue for async tasks
        self.task_queue = deque()

        # Setup UI components
        self._setup_ui()

        # Initialize command framework
        self._setup_commands()

        # Initialize refactored components
        self._initialize_refactored_components()

    def _initialize_logging(self):
        """Initialize logging with proper levels."""
        create_logger("full_cli_fixed", level=LogLevel.INFO)
        create_logger("llm_prompts", level=LogLevel.DEBUG)
        create_logger("tools", level=LogLevel.INFO)
        create_logger("context", level=LogLevel.DEBUG)
        create_logger("streaming_handler", level=LogLevel.INFO)
        create_logger("tool_execution", level=LogLevel.INFO)

    def _initialize_core_components(self):
        """Initialize core components like conversation and session managers."""
        # Initialize conversation manager
        self.conversation_manager = ConversationManager()

        # Initialize session manager
        self.session = create_session(
            max_context_tokens=self.app_config.context.MAX_CONTEXT_TOKENS,
            exit_on_error=self.exit_on_tool_error
        )

        # Initialize tools manager
        self.tools_manager = ToolsManager(
            root_dir=self.session.get_working_directory(),
            format_type=self.app_config.tools.TOOL_FORMAT
        )

        # Get available tools
        self.available_tools = self.tools_manager.list_tools()
        info("full_cli_fixed", f"Loaded {len(self.available_tools)} tools")

        # Compile system prompt with current mode
        self.system_prompt = self._compile_system_prompt()

    def _initialize_llm_endpoint(self):
        """Initialize the LLM endpoint from configuration."""
        llm_config = self.config.get("llm_server", {})
        self.llm_endpoint = LLMEndpoint(
            host=llm_config.get("host", self.app_config.DEFAULT_LLM_HOST),
            port=llm_config.get("port", self.app_config.DEFAULT_LLM_PORT),
            path=llm_config.get("endpoint", self.app_config.DEFAULT_LLM_ENDPOINT),
            temperature=llm_config.get("temperature", self.app_config.DEFAULT_TEMPERATURE),
            max_tokens=llm_config.get("max_tokens", self.app_config.context.DEFAULT_MAX_RESPONSE_TOKENS)
        )

    def _initialize_refactored_components(self):
        """Initialize the new refactored components."""
        # Initialize clean architecture components

        # 1. Pure LLM streaming service (no UI dependencies)
        self.llm_service = LLMStreamingService(
            llm_endpoint=self.llm_endpoint,
            timeout_seconds=self.app_config.streaming.STREAM_TIMEOUT_SECONDS,
            log_prompts=True
        )

        # 2. UI coordinator (no LLM dependencies)
        self.ui_coordinator = UIStreamingCoordinator(
            ui_controller=self.ui,
            spinner_widget=self.spinner,
            on_status_update=self.update_status_with_context  # Add callback to update status
        )

        # 3. Integration layer that combines them
        self.streaming_integration = StreamingIntegration(
            llm_service=self.llm_service,
            ui_coordinator=self.ui_coordinator,
            conversation_manager=self.conversation_manager,
            config=self.app_config
        )

        # Initialize tool execution manager
        self.tool_manager = ToolExecutionManager(
            tools_manager=self.tools_manager,
            conversation_manager=self.conversation_manager,
            session_manager=self.session,
            ui_controller=self.ui,
            config=self.app_config
        )

        # Set exit on error flag
        self.tool_manager.set_exit_on_error(self.exit_on_tool_error)

    def _recompile_prompt_for_mode(self, new_mode: str, mode_info: dict):
        """Recompile system prompt for a new mode and update LLM parameters."""
        info("full_cli_fixed", f"Switching to {new_mode} mode")

        # Update current mode
        self.current_mode = new_mode

        # Recompile system prompt
        self.system_prompt = self._compile_system_prompt(new_mode)

        # Update LLM endpoint parameters
        if self.llm_endpoint:
            temperature = mode_info.get("temperature", 0.7)
            max_tokens = mode_info.get("max_tokens", 2000)

            self.llm_endpoint.temperature = temperature
            self.llm_endpoint.max_tokens = max_tokens

            info("full_cli_fixed", f"Updated LLM params: temp={temperature}, tokens={max_tokens}")

        # Apply seed prompts if configured and conversation is empty
        seed_prompts = mode_info.get("seed_prompts", {})
        if seed_prompts and len(self.conversation_manager.get_all_messages()) == 0:
            self._apply_seed_prompts(seed_prompts)

        # Update header to show current mode
        self._update_header()

    def _apply_seed_prompts(self, seed_prompts: dict):
        """Apply seed prompts to initialize the conversation.

        Args:
            seed_prompts: Dictionary with optional 'user' and 'assistant' prompts
        """
        user_prompt = seed_prompts.get("user")
        assistant_prompt = seed_prompts.get("assistant")

        # Add seed user message if provided
        if user_prompt:
            info("full_cli_fixed", "Adding seed user prompt to conversation")
            self.conversation_manager.add_user_message(user_prompt)

            # Display in UI
            if self.ui:
                self.ui.add_message("You", user_prompt, "user")

        # Add seed assistant message if provided
        if assistant_prompt:
            info("full_cli_fixed", "Adding seed assistant prompt to conversation")
            self.conversation_manager.add_assistant_message(assistant_prompt)

            # Display in UI
            if self.ui:
                self.ui.add_message("Assistant", assistant_prompt, "assistant")

        # Update context usage after adding seed prompts
        if user_prompt or assistant_prompt:
            self.update_status_with_context()

    def _update_header(self):
        """Update the header with current mode information."""
        if self.ui and self.ui.header:
            current_date = datetime.now().strftime("%Y-%m-%d")
            working_dir = os.getcwd()

            # Get mode icon and name
            mode_info = self.prompt_modes.get(self.current_mode, {})
            icon = mode_info.get("icon", "")
            name = mode_info.get("name", self.current_mode.title())

            header_text = f"{self.app_config.APP_NAME} | {icon} {name} | {current_date} | {working_dir}"
            self.ui.set_header(header_text)

    def _run_event_loop(self):
        """Run the asyncio event loop in a separate thread."""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def _setup_commands(self):
        """Setup command framework with context."""
        # Create command context
        self.command_context = CommandContext(
            ui=self.ui,
            session=self.session,
            conversation=self.conversation_manager,
            config=self.config,
            tools_manager=self.tools_manager,
            llm_endpoint=self.llm_endpoint
        )

        # Store app instance and current mode in context
        self.command_context.set_app_state("app_instance", self)
        self.command_context.set_app_state("current_prompt_mode", self.current_mode)

        # Set up callbacks
        self.command_context.on_message = self._add_message_with_scroll
        self.command_context.on_redraw = self.draw_all
        self.command_context.on_exit = lambda: setattr(self, 'running', False)

        # Create command manager
        self.command_manager = create_command_manager(self.command_context)

    def _add_message_with_scroll(self, sender: str, text: str, color: str = "default"):
        """Add a message and scroll to bottom."""
        if self.ui:
            self.ui.add_message(sender, text, color)
            if hasattr(self.ui, 'messages') and hasattr(self.ui.messages, 'scroll_to_bottom'):
                self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def _setup_ui(self):
        """Setup the component-based UI."""
        try:
            # Get current date and working directory
            current_date = datetime.now().strftime("%Y-%m-%d")
            working_dir = os.getcwd()

            # Get mode icon and name
            mode_info = self.prompt_modes.get(self.current_mode, {})
            icon = mode_info.get("icon", "")
            name = mode_info.get("name", self.current_mode.title())

            # Build UI with components
            header_text = f"{self.app_config.APP_NAME} | {icon} {name} | {current_date} | {working_dir}"

            self.ui = UIBuilder(self.stdscr) \
                .with_header(header_text) \
                .with_footer("Ctrl+Enter: Send | Enter: New line | ESC: Interrupt | /help: Commands | Ctrl+C: Quit") \
                .with_message_list() \
                .with_multiline_input("> ", max_lines=self.app_config.display.MAX_INPUT_LINES) \
                .build()

            # Set the UI controller to not be running since we manage our own loop
            self.ui.running = False

            # Set callbacks
            self.ui.on_input = self.handle_user_input
            self.ui.on_command = self.handle_user_input  # Route commands through same handler
            self.ui.on_escape = self.handle_escape
            self.ui.on_quit = lambda: False  # Return False to keep running

            # Initial status
            self.update_status_with_context()

            info("full_cli_fixed", "UI setup completed successfully")
        except Exception as e:
            error("full_cli_fixed", f"Failed to setup UI: {e}")
            raise

    def _compile_system_prompt(self, mode_override: str = None) -> str:
        """Compile system prompt with tool definitions and context information."""
        # Use override mode or current mode
        mode = mode_override or self.current_mode

        # Get mode configuration
        mode_info = self.prompt_modes.get(mode, {})
        prompt_file_path = mode_info.get("prompt_file", "prompts/system_prompt.md")

        # Build full path
        prompt_file = Path(__file__).parent.parent / prompt_file_path

        # Read base prompt if it exists
        if prompt_file.exists():
            with open(prompt_file, 'r') as f:
                base_prompt = f.read()
        else:
            # Fallback to default prompt
            default_file = Path(__file__).parent.parent / "prompts" / "system_prompt.md"
            if default_file.exists():
                with open(default_file, 'r') as f:
                    base_prompt = f.read()
            else:
                base_prompt = "You are a helpful AI assistant. Be brief and direct."

        # Compile with context
        compiled = compile_with_context(
            system_prompt=base_prompt,
            context_preset='standard',
            context_kwargs={
                'working_directory': self.session.get_working_directory(),
                'session_id': self.session.session_id if hasattr(self.session, 'session_id') else None
            },
            include_tools=True,
            tool_format=self.app_config.tools.TOOL_FORMAT,
            tools_manager=self.tools_manager
        )

        return compiled

    def _calculate_context_usage(self) -> float:
        """Calculate context usage percentage."""
        self.session.update_context(self.conversation_manager.get_all_messages())
        return self.session.get_context_stats().usage_percentage

    def _should_compact_context(self) -> bool:
        """Check if context should be compacted."""
        return self.session.should_compact_context()

    def update_status_with_context(self):
        """Update status with context usage info."""
        context_usage = self._calculate_context_usage()
        stats = self.session.get_context_stats()

        # Create or update the persistent ContextDisplay widget
        if self.context_display is None:
            self.context_display = ContextDisplay(
                usage_percentage=context_usage,
                total_tokens=stats.total_tokens,
                max_tokens=stats.max_tokens
            )
        else:
            # Update the widget's values
            self.context_display.usage_percentage = context_usage
            self.context_display.total_tokens = stats.total_tokens
            self.context_display.max_tokens = stats.max_tokens

        # Set the widget's streaming state
        self.context_display.set_streaming(self.streaming)

        # Get status based on current state
        status, color = self.context_display.get_current_status(self.spinner)

        self.ui.set_footer(status, color)

    def set_streaming(self, is_streaming: bool):
        """Set the streaming state for the status bar.

        Args:
            is_streaming: True if streaming is active, False otherwise
        """
        self.streaming = is_streaming
        self.update_status_with_context()
        self.draw_all()  # Refresh UI to show the status change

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

        # Always redraw after handling input
        self.draw_all()

    def handle_command(self, command: str, args: List[str] = None):
        """Handle slash commands using command framework."""
        args = args or []

        # Update command context
        self.command_context.ui = self.ui

        # Execute command
        result = self.command_manager.execute_command(command, args, self.command_context)

        # Handle result
        if result.status == CommandStatus.ERROR:
            self.ui.add_message("System", result.message or f"Command failed: /{command}", "error")
        elif result.status == CommandStatus.SUCCESS and result.message and not result.needs_redraw:
            self.ui.add_message("System", result.message, "success")

        # Check if we should exit
        if not self.running:
            return

        # Redraw if needed
        if result.needs_redraw:
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    def handle_escape(self):
        """Handle ESC key - interrupt streaming."""
        if self.streaming:
            self.streaming_integration.interrupt()
            info("full_cli_fixed", "User interrupted streaming")
            # UI coordinator already handles the interrupt display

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
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

            # Check if context needs compacting
            if self._should_compact_context():
                await self.compact_context()

            # Update context stats
            self.session.update_context(self.conversation_manager.get_all_messages())
            self.update_status_with_context()

            # Prepare messages for LLM
            messages = self._prepare_messages()

            # Stream response from LLM using our new handler
            await self._stream_and_process_response(messages)

        except Exception as e:
            error("full_cli_fixed", f"Error processing input: {e}")
            self.ui.add_message("System", f"❌ Error: {e}", "error")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

    async def _stream_and_process_response(self, messages: List[Dict[str, Any]]):
        """Stream response and process with tools using clean architecture."""

        # Log the complete JSON structure being sent to LLM
        import json
        from datetime import datetime

        llm_payload = {
            "timestamp": datetime.now().isoformat(),
            "mode": self.current_mode,
            "model": self.llm_endpoint.model if hasattr(self.llm_endpoint, 'model') else "unknown",
            "temperature": self.llm_endpoint.temperature,
            "max_tokens": self.llm_endpoint.max_tokens,
            "message_count": len(messages),
            "system_prompt_length": len(messages[0]['content']) if messages else 0,
            "messages": messages
        }

        # Save to a dedicated log file
        log_file = Path(__file__).parent.parent / "logs" / "llm_prompts.json"
        log_file.parent.mkdir(exist_ok=True)

        with open(log_file, 'w') as f:
            json.dump(llm_payload, f, indent=2, ensure_ascii=False)

        info("full_cli_fixed", f"LLM prompt logged to logs/llm_prompts.json (mode: {self.current_mode}, {len(messages)} messages)")

        # Also save just the system prompt for easy inspection
        system_prompt_file = Path(__file__).parent.parent / "logs" / f"system_prompt_{self.current_mode}.txt"
        if messages and messages[0].get('role') == 'system':
            with open(system_prompt_file, 'w') as f:
                f.write(messages[0]['content'])
            debug("full_cli_fixed", f"System prompt saved to logs/system_prompt_{self.current_mode}.txt")

        # Update streaming state
        self.set_streaming(True)

        try:
            # Define completion callback for processing
            async def on_complete(full_response: str):
                """Handle complete response."""
                # Process response for tool calls using tool manager
                should_continue, had_tool_calls = await self.tool_manager.process_response(full_response)

                # If tool execution stopped the process, mark as not running
                if not should_continue:
                    self.running = False
                    return

                # If there were tool calls, need to get another response
                if had_tool_calls:
                    # Tool calls were executed, get LLM's follow-up response
                    messages = self._prepare_messages()
                    await self._stream_and_process_response(messages)

            # Stream using the clean architecture
            # The integration layer handles:
            # - LLM communication (via llm_service)
            # - UI updates (via ui_coordinator)
            # - Response processing
            response = await self.streaming_integration.stream_and_process(
                messages,
                on_complete=on_complete
            )

            # If no response (error or interrupt), it's already handled by integration
            if response is None:
                info("full_cli_fixed", "No response received from LLM")

        finally:
            self.set_streaming(False)

    async def compact_context(self):
        """Compact conversation context by requesting LLM to summarize."""
        info("context", "Requesting conversation summary from LLM")

        self.ui.add_message("System", "♻️ Compacting conversation context...", "warning")
        self.ui.messages.scroll_to_bottom()
        self.draw_all()

        # Get current messages (excluding system prompt)
        messages = self.conversation_manager.get_all_messages()
        non_system_messages = [msg for msg in messages if msg.get("role") != "system"]

        # If there are few messages, no need to compact
        if len(non_system_messages) < self.app_config.context.COMPACT_THRESHOLD_MESSAGES:
            self.ui.add_message("System", "✓ Context is still small, no compaction needed", "success")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()
            return

        # Calculate how many messages to summarize
        messages_to_summarize = int(len(non_system_messages) * self.app_config.context.COMPACT_RATIO)
        older_messages = non_system_messages[:messages_to_summarize]
        recent_messages = non_system_messages[messages_to_summarize:]

        # Create summarization request
        summary_request = """Please provide a concise summary of our conversation so far. Include:
1. The main topics we discussed
2. Any important decisions or conclusions
3. Key information that should be remembered
4. Any pending tasks or questions

Keep the summary brief but comprehensive. Format it as a single message."""

        # Prepare messages for summarization
        summary_messages = [
            {"role": "system", "content": "You are a helpful assistant that creates concise conversation summaries."},
        ]
        summary_messages.extend(older_messages)
        summary_messages.append({"role": "user", "content": summary_request})

        try:
            # Get summary from LLM
            client = LLMClient(self.llm_endpoint)
            response_text = await self._get_llm_summary(client, summary_messages)

            if response_text:
                # Clear and rebuild conversation
                self.conversation_manager.clear_conversation()

                # Add summary
                summary_message = f"[Previous conversation summary]:\n{response_text}\n\n[End of summary. Recent messages follow.]"
                self.conversation_manager.add_user_message(summary_message)

                # Add back recent messages
                for msg in recent_messages:
                    if msg["role"] == "user":
                        self.conversation_manager.add_user_message(msg["content"])
                    elif msg["role"] == "assistant":
                        self.conversation_manager.add_assistant_message(msg["content"])

                # Update session context
                self.session.update_context(self.conversation_manager.get_all_messages())

                self.ui.add_message("System", f"✓ Context compacted. Kept {len(recent_messages)} recent messages with summary.", "success")
                info("context", f"Context compacted: {len(older_messages)} messages summarized, {len(recent_messages)} kept")
            else:
                self._fallback_compact_context(recent_messages)

        except Exception as e:
            error("context", f"Failed to get summary from LLM: {e}")
            self._fallback_compact_context(recent_messages)

        self.ui.messages.scroll_to_bottom()
        self.draw_all()

    async def _get_llm_summary(self, client, messages) -> str:
        """Get a summary from the LLM without streaming."""
        from concurrent.futures import ThreadPoolExecutor

        response_text = ""
        complete_event = asyncio.Event()

        def on_token(token: str, is_complete: bool):
            nonlocal response_text
            if not is_complete:
                response_text += token
            else:
                complete_event.set()

        # Send request in thread pool
        with ThreadPoolExecutor() as executor:
            future = executor.submit(client.send, messages, on_token)

            # Wait for completion with timeout
            try:
                await asyncio.wait_for(
                    complete_event.wait(),
                    timeout=self.app_config.context.SUMMARY_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                error("context", "Summary request timed out")
                return ""

        return response_text.strip()

    def _fallback_compact_context(self, recent_messages):
        """Fallback context compaction by simple truncation."""
        self.conversation_manager.clear_conversation()
        self.conversation_manager.add_user_message("[Previous messages truncated to maintain context window]")

        for msg in recent_messages:
            if msg["role"] == "user":
                self.conversation_manager.add_user_message(msg["content"])
            elif msg["role"] == "assistant":
                self.conversation_manager.add_assistant_message(msg["content"])

        self.ui.add_message("System", "⚠️ Context truncated (summary unavailable)", "warning")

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

    def draw_all(self):
        """Draw all UI components."""
        try:
            self.ui.draw()
            self.stdscr.refresh()
        except curses.error:
            # Ignore curses errors during drawing
            pass

    def cleanup(self):
        """Cleanup resources."""
        self.running = False
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
        if self.loop_thread and self.loop_thread.is_alive():
            self.loop_thread.join(timeout=self.app_config.EVENT_LOOP_JOIN_TIMEOUT)

    def run(self):
        """Run the main application loop (synchronous)."""
        try:
            # Show welcome message
            current_date = datetime.now().strftime("%A, %B %d, %Y")
            working_dir = os.getcwd()

            mode_info = (f"{SymbolSets.STOP} Exit-on-error mode enabled (-e flag)"
                        if self.exit_on_tool_error
                        else f"{SymbolSets.SUCCESS} Normal mode")

            # Get current prompt mode info
            current_mode_info = self.prompt_modes.get(self.current_mode, {})
            mode_icon = current_mode_info.get("icon", "")
            mode_name = current_mode_info.get("name", self.current_mode.title())
            mode_desc = current_mode_info.get("description", "")

            # Use WelcomeMessage widget
            welcome_builder = WelcomeMessage(self.app_config.APP_NAME)
            welcome_builder.add_info(f"{SymbolSets.CALENDAR} Date", current_date)
            welcome_builder.add_info(f"{SymbolSets.FOLDER} Working Directory", working_dir)
            welcome_builder.add_info(f"{SymbolSets.SETTINGS} Mode", mode_info)
            welcome_builder.add_info(f"🎭 Prompt Mode", f"{mode_icon} {mode_name} - {mode_desc}")
            welcome_builder.add_separator()

            # Show available prompt modes
            if self.prompt_modes:
                mode_list = []
                for mode_id, mode_data in self.prompt_modes.items():
                    icon = mode_data.get("icon", "")
                    name = mode_data.get("name", mode_id.title())
                    mode_list.append(f"{icon} {name} (/mode {mode_id})")
                welcome_builder.add_section("🎭 Available Modes", mode_list)

            welcome_builder.add_section("📋 Commands", [
                "/help - Show all available commands",
                "/mode - Switch prompt modes",
                "/clear - Clear conversation history",
                "ESC - Interrupt streaming responses"
            ])

            welcome = welcome_builder.build()
            self.ui.add_message("System", welcome, "success")
            self.ui.messages.scroll_to_bottom()
            self.draw_all()

            # Apply seed prompts for the initial mode if configured
            initial_mode_info = self.prompt_modes.get(self.current_mode, {})
            seed_prompts = initial_mode_info.get("seed_prompts", {})
            if seed_prompts and (seed_prompts.get("user") or seed_prompts.get("assistant")):
                self._apply_seed_prompts(seed_prompts)
                self.draw_all()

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
                            self.process_input(data)

                    # Try to get a key (non-blocking)
                    try:
                        key = self.stdscr.getch()

                        if key != -1:  # -1 means no key was pressed
                            # Let UI handle the key first
                            key_handled = self.ui.handle_key(key)

                            # Process special keys if UI didn't handle them
                            if not key_handled:
                                if key == 27:  # ESC
                                    self.handle_escape()
                                elif key == 3:  # Ctrl+C
                                    info("full_cli_fixed", "Ctrl+C pressed, exiting")
                                    break

                            # Redraw after key handling
                            self.draw_all()
                    except curses.error:
                        pass

                    # Small delay to prevent CPU spinning
                    time.sleep(self.app_config.MAIN_LOOP_DELAY)

                except Exception as e:
                    error("full_cli_fixed", f"Error in main loop: {e}")
                    # Continue running even if there's an error

        except KeyboardInterrupt:
            info("full_cli_fixed", "Application interrupted by user")
        except Exception as e:
            error("full_cli_fixed", f"Application error: {e}")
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
        with open(AppConfig().logging.ERROR_LOG_FILE, "w") as f:
            f.write(f"Error: {e}\n")
            f.write(traceback.format_exc())
        raise


if __name__ == "__main__":
    import argparse

    # Parse command-line arguments
    parser = argparse.ArgumentParser(description='Full CLI - AI Assistant (Refactored)')
    parser.add_argument('-e', '--exit-on-error', action='store_true',
                        help='Exit on tool call errors (useful for debugging)')
    args = parser.parse_args()

    # Store exit-on-error flag in environment
    if args.exit_on_error:
        os.environ[AppConfig().tools.EXIT_ON_ERROR_ENV_VAR] = '1'

    # Run with curses
    curses.wrapper(main)