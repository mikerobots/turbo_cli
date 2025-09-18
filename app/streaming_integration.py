#!/usr/bin/env python3
"""
Streaming Integration - Combines LLM streaming with UI coordination.
"""

import asyncio
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
from datetime import datetime

from libs.messaging import format_messages_as_chatml
from libs.messaging.filters.repetition_filter import check_for_repetition
from libs.logging_manager import info, error, warning

from .llm_streaming_service import LLMStreamingService, StreamingResult, StreamStatus
from .ui_streaming_coordinator import UIStreamingCoordinator
from .cli_config import AppConfig


class StreamingIntegration:
    """
    Integrates LLM streaming with UI updates and response processing.

    This class orchestrates:
    1. LLM communication (via LLMStreamingService)
    2. UI updates (via UIStreamingCoordinator)
    3. Response processing (repetition detection, logging)
    4. Conversation management
    """

    def __init__(self,
                 llm_service: LLMStreamingService,
                 ui_coordinator: UIStreamingCoordinator,
                 conversation_manager: Any,
                 config: Optional[AppConfig] = None):
        """
        Initialize the streaming integration.

        Args:
            llm_service: LLM streaming service
            ui_coordinator: UI streaming coordinator
            conversation_manager: Conversation manager
            config: Application configuration
        """
        self.llm_service = llm_service
        self.ui_coordinator = ui_coordinator
        self.conversation = conversation_manager
        self.config = config or AppConfig()

        # For repetition detection
        self._token_count = 0
        self._accumulated_text = ""

    async def stream_and_process(self,
                                messages: List[Dict[str, Any]],
                                on_complete: Optional[Callable[[str], Any]] = None) -> Optional[str]:
        """
        Stream a response and process it.

        Args:
            messages: Messages to send to LLM
            on_complete: Optional async callback with complete response

        Returns:
            Complete response text or None if failed
        """
        # Reset state
        self._token_count = 0
        self._accumulated_text = ""

        # Log the prompt if configured
        if self.config:
            self._log_prompt(messages)

        # Prepare UI for streaming
        self.ui_coordinator.begin_streaming()

        # Callbacks for LLM service
        def on_token_received(token: str):
            """Called when a token is received."""
            self._token_count += 1
            self._accumulated_text += token

            # Update UI with the token
            self.ui_coordinator.display_response_chunk(token)

            # Let UI coordinator handle the notification
            self.ui_coordinator.on_token_received()

            # Check for repetition periodically
            if self._should_check_repetition():
                self._check_and_handle_repetition()

        def on_status_change(status: StreamStatus):
            """Called when streaming status changes."""
            self.ui_coordinator.on_status_change(status)

        try:
            # Start streaming (this blocks until complete)
            info("streaming_integration", f"Starting stream with {len(messages)} messages")

            # Create a task for the actual streaming
            result = await self._stream_with_display(
                messages,
                on_token_received,
                on_status_change
            )

            if result.status == StreamStatus.COMPLETED:
                # Success - process the complete response
                complete_text = result.response_text

                # Finalize UI display
                self.ui_coordinator.finalize_response(complete_text)

                # Add to conversation
                self.conversation.add_assistant_message(complete_text)

                # Call completion callback if provided
                if on_complete:
                    await on_complete(complete_text)

                info("streaming_integration",
                     f"Stream completed: {result.token_count} tokens in {result.duration_seconds:.2f}s")

                return complete_text

            elif result.status == StreamStatus.INTERRUPTED:
                warning("streaming_integration", "Stream was interrupted")
                return None

            elif result.status == StreamStatus.TIMEOUT:
                error("streaming_integration", "Stream timed out")
                return None

            else:
                error("streaming_integration", f"Stream failed: {result.error}")
                return None

        except Exception as e:
            error("streaming_integration", f"Streaming error: {e}")
            return None

    async def _stream_with_display(self,
                                  messages: List[Dict[str, Any]],
                                  on_token_received: Callable,
                                  on_status_change: Callable) -> StreamingResult:
        """
        Stream with progressive display updates.

        This method handles the actual streaming and coordinates display updates.
        """
        # We need to create a custom streaming approach that allows us to
        # capture tokens for display while keeping the LLM service pure

        # For now, use the async streaming method
        result = await self.llm_service.stream_async(
            messages,
            on_token_received,
            on_status_change
        )

        # The actual text display happens through the UI coordinator
        # which manages its own display buffer

        return result

    def interrupt(self):
        """Interrupt the current streaming operation."""
        self.llm_service.interrupt()

    def _should_check_repetition(self) -> bool:
        """Check if repetition detection should run."""
        return (self._token_count % self.config.streaming.REPETITION_CHECK_INTERVAL == 0 and
                self._token_count > self.config.streaming.REPETITION_MIN_TOKENS)

    def _check_and_handle_repetition(self):
        """Check for repetition in accumulated text."""
        # Get current text from UI coordinator
        current_text = self.ui_coordinator.get_current_response()

        if current_text:
            has_repetition, rep_desc = check_for_repetition(current_text)
            if has_repetition:
                warning("streaming_integration", f"Repetition detected: {rep_desc}")
                # Interrupt the stream
                self.interrupt()
                # Add warning to UI
                warning_msg = f"\n\n[⚠️ Response stopped due to repetition: {rep_desc}]"
                self.ui_coordinator.display_response_chunk(warning_msg)

    def _log_prompt(self, messages: List[Dict[str, Any]]):
        """Log the prompt for debugging."""
        log_dir = Path(__file__).parent.parent / "logs"
        log_dir.mkdir(exist_ok=True)

        # Format messages
        prompt_text = format_messages_as_chatml(messages)

        # Log to file
        log_file = log_dir / self.config.logging.PROMPT_LOG_FILE

        with open(log_file, "a") as f:
            f.write("\n" + "=" * 80 + "\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            f.write(f"Messages: {len(messages)}\n")
            f.write("-" * 80 + "\n")
            f.write(prompt_text)
            f.write("\n" + "=" * 80 + "\n\n")

        info("streaming_integration", f"Prompt logged to: {log_file}")