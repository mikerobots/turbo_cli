#!/usr/bin/env python3
"""
Streaming handler for LLM responses with callback management.
"""

import asyncio
import threading
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

from libs.llm_stream import LLMClient, LLMEndpoint
from libs.messaging import format_messages_as_chatml
from libs.messaging.filters.repetition_filter import check_for_repetition
from libs.logging_manager import info, error, warning

from .cli_config import AppConfig


class CallbackManager:
    """Manages async/sync callback conversions for threading compatibility."""

    def __init__(self, event_loop: asyncio.AbstractEventLoop):
        """Initialize with the event loop to use for async operations."""
        self.loop = event_loop

    def wrap_async_callback(self, async_func: Callable, timeout: float = 10) -> Callable:
        """Convert an async callback to sync for threading compatibility.

        Args:
            async_func: Async function to wrap
            timeout: Timeout in seconds for the async operation

        Returns:
            Synchronous wrapper function
        """
        def sync_wrapper(*args, **kwargs):
            """Synchronous wrapper that schedules async function."""
            future = asyncio.run_coroutine_threadsafe(
                async_func(*args, **kwargs),
                self.loop
            )
            try:
                return future.result(timeout=timeout)
            except Exception as e:
                error("streaming_handler", f"Error in async callback: {e}")
                raise

        return sync_wrapper


class PromptLogger:
    """Handles logging of prompts and messages to files."""

    def __init__(self, config: AppConfig):
        """Initialize with application configuration."""
        self.config = config
        self.log_dir = Path(__file__).parent.parent / "logs"
        self.log_dir.mkdir(exist_ok=True)

    def log_prompt(self, messages: List[Dict[str, Any]], prompt_text: str):
        """Log the prompt and messages to files.

        Args:
            messages: List of message dictionaries
            prompt_text: Formatted prompt text
        """
        # Log full prompt
        prompt_log_file = self.log_dir / self.config.logging.PROMPT_LOG_FILE

        with open(prompt_log_file, "a") as f:
            f.write("\n" + self.config.logging.LOG_SEPARATORS + "\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Messages count: {len(messages)}\n")
            f.write(self.config.logging.LOG_SUB_SEPARATORS + "\n")
            f.write("Full ChatML prompt as sent to LLM:\n")
            f.write(self.config.logging.LOG_SUB_SEPARATORS + "\n")
            f.write(prompt_text)
            f.write("\n" + self.config.logging.LOG_SEPARATORS + "\n\n")

        info("streaming_handler", f"ChatML prompt logged to: {prompt_log_file}")

        # Log system prompt separately
        self.log_system_prompt(messages)

    def log_system_prompt(self, messages: List[Dict[str, Any]]):
        """Log the system prompt separately for debugging.

        Args:
            messages: List of message dictionaries
        """
        debug_log_file = self.log_dir / self.config.logging.SYSTEM_PROMPT_LOG_FILE

        with open(debug_log_file, "w") as f:
            for msg in messages:
                if msg.get("role") == "system":
                    f.write("SYSTEM PROMPT:\n")
                    f.write(self.config.logging.LOG_SUB_SEPARATORS + "\n")
                    f.write(msg.get("content", ""))
                    f.write("\n" + self.config.logging.LOG_SUB_SEPARATORS + "\n")
                    break


class StreamingHandler:
    """Handles streaming responses from LLM with UI updates and callbacks."""

    def __init__(self,
                 llm_endpoint: LLMEndpoint,
                 ui_controller: Any,
                 event_loop: asyncio.AbstractEventLoop,
                 config: Optional[AppConfig] = None):
        """Initialize streaming handler.

        Args:
            llm_endpoint: LLM endpoint configuration
            ui_controller: UI controller for display updates
            event_loop: Event loop for async operations
            config: Application configuration (uses default if None)
        """
        self.llm_endpoint = llm_endpoint
        self.ui = ui_controller
        self.loop = event_loop
        self.config = config or AppConfig()

        self.callback_manager = CallbackManager(event_loop)
        self.prompt_logger = PromptLogger(self.config)

        # Streaming state
        self.streaming = False
        self.stream_interrupt = threading.Event()
        self.spinner = None  # Set by caller if needed

    async def stream_response(self,
                             messages: List[Dict[str, Any]],
                             on_complete: Optional[Callable] = None,
                             spinner_widget: Optional[Any] = None) -> Optional[str]:
        """Stream response from LLM with interrupt support.

        Args:
            messages: Messages to send to LLM
            on_complete: Optional async callback for completion
            spinner_widget: Optional spinner widget for animation

        Returns:
            Complete response text or None if interrupted/failed
        """
        self.streaming = True
        self.stream_interrupt.clear()
        self.spinner = spinner_widget

        if self.spinner:
            self.spinner.reset()

        # Format messages
        prompt_text = format_messages_as_chatml(messages)

        # Log the prompt
        info("streaming_handler", f"Sending ChatML prompt to LLM with {len(messages)} messages")
        self.prompt_logger.log_prompt(messages, prompt_text)

        # Update UI status
        self._update_streaming_status(True)

        try:
            client = LLMClient(self.llm_endpoint)

            complete_event = threading.Event()
            first_token = True
            token_count = 0
            current_text = ""
            final_response = ""  # Store the complete response

            def on_token(token: str, is_complete: bool):
                """Handle streaming tokens."""
                nonlocal first_token, token_count, current_text, final_response

                if self.stream_interrupt.is_set():
                    return

                if not is_complete:
                    token_count += 1
                    current_text += token

                    # Update spinner
                    self._update_streaming_status(True)

                    # Check for repetition
                    if self._should_check_repetition(token_count):
                        has_repetition, rep_desc = check_for_repetition(current_text)
                        if has_repetition:
                            self._handle_repetition(client, current_text, rep_desc)
                            return

                    # Update UI
                    self._update_ui_with_token(token, first_token, token_count, current_text)
                    if first_token:
                        first_token = False
                else:
                    # is_complete=True means we have the final response
                    # Token contains the complete response when is_complete=True
                    final_response = token if token else current_text

            # Setup completion callback
            completion_callback = None
            if on_complete:
                async def async_complete_wrapper(full_response: str):
                    """Async wrapper for completion."""
                    nonlocal final_response
                    # Store the complete response
                    final_response = full_response
                    # Final UI update
                    self._finalize_ui_display(full_response)
                    # Call provided callback
                    await on_complete(full_response)
                    complete_event.set()

                # Convert to sync for threading
                completion_callback = self.callback_manager.wrap_async_callback(
                    async_complete_wrapper,
                    timeout=self.config.streaming.COMPLETION_TIMEOUT_SECONDS
                )
            else:
                def simple_complete(full_response: str):
                    """Simple completion without async callback."""
                    nonlocal final_response
                    # Store the complete response
                    final_response = full_response
                    self._finalize_ui_display(full_response)
                    complete_event.set()

                completion_callback = simple_complete

            # Start streaming
            client.send(
                messages,
                response_callback=on_token,
                completion_callback=completion_callback
            )

            # Wait for completion or interrupt
            self._wait_for_completion(client, complete_event)

            # Return the final response, not the partial current_text
            return final_response if final_response else current_text

        except Exception as e:
            error("streaming_handler", f"Error streaming response: {e}")
            self._show_error(f"❌ Error: {e}")
            return None
        finally:
            self.streaming = False
            self._update_streaming_status(False)

    def _should_check_repetition(self, token_count: int) -> bool:
        """Check if repetition detection should run."""
        return (token_count % self.config.streaming.REPETITION_CHECK_INTERVAL == 0 and
                token_count > self.config.streaming.REPETITION_MIN_TOKENS)

    def _handle_repetition(self, client: LLMClient, current_text: str, rep_desc: str):
        """Handle detected repetition in response."""
        warning_msg = f"\n\n[⚠️ Response stopped due to repetition: {rep_desc}]"
        current_text += warning_msg

        # Update UI with warning
        if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
            self.ui.messages.messages[-1]['text'] = current_text
            self.ui.messages.scroll_to_bottom()
            self._draw_ui()

        client.stop()
        info("streaming_handler", f"Repetition detected, stopping stream: {rep_desc}")

    def _update_ui_with_token(self, token: str, first_token: bool, token_count: int, current_text: str):
        """Update UI with new token."""
        if first_token:
            self.ui.add_message("Assistant", token, "assistant")
            self.ui.messages.scroll_to_bottom()
            self._draw_ui()
        else:
            # Update existing message
            if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
                self.ui.messages.messages[-1]['text'] += token

                # Update display periodically
                if self._should_update_display(token, token_count, current_text):
                    self.ui.messages.scroll_to_bottom()
                    self._draw_ui()

    def _should_update_display(self, token: str, token_count: int, current_text: str) -> bool:
        """Determine if display should be updated."""
        return ('\n' in token or
                token_count % self.config.streaming.TOKEN_UPDATE_FREQUENCY == 0 or
                len(current_text) % self.config.streaming.DISPLAY_UPDATE_FREQUENCY == 0)

    def _finalize_ui_display(self, full_response: str):
        """Finalize UI with complete response."""
        if self.ui.messages.messages and self.ui.messages.messages[-1]['sender'] == 'Assistant':
            self.ui.messages.messages[-1]['text'] = full_response
            self.ui.messages.scroll_to_bottom()
            self._draw_ui()

    def _wait_for_completion(self, client: LLMClient, complete_event: threading.Event):
        """Wait for streaming completion or interrupt."""
        start_time = time.time()

        while not complete_event.is_set():
            if self.stream_interrupt.wait(0.1):
                # Interrupted by user
                client.stop()
                break

            # Check for timeout
            if time.time() - start_time > self.config.streaming.STREAM_TIMEOUT_SECONDS:
                warning("streaming_handler", "Response streaming timed out")
                self._show_warning("⚠️ Response timed out after 5 minutes")
                client.stop()
                break

    def _update_streaming_status(self, is_streaming: bool):
        """Update UI status for streaming state."""
        # This would typically call back to the main app to update status
        # Keeping it simple for now - can be extended
        if hasattr(self, '_status_callback'):
            self._status_callback(is_streaming)

    def _show_error(self, message: str):
        """Show error in UI."""
        self.ui.add_message("System", message, "error")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _show_warning(self, message: str):
        """Show warning in UI."""
        self.ui.add_message("System", message, "warning")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _draw_ui(self):
        """Draw UI (handles curses errors)."""
        try:
            self.ui.draw()
            if hasattr(self.ui, 'stdscr'):
                self.ui.stdscr.refresh()
        except:
            # Ignore curses errors
            pass

    def interrupt(self):
        """Interrupt the current streaming operation."""
        self.stream_interrupt.set()
        info("streaming_handler", "Streaming interrupted by user")

    def set_status_callback(self, callback: Callable):
        """Set callback for status updates."""
        self._status_callback = callback