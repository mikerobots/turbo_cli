#!/usr/bin/env python3
"""
LLM Streaming Service - Pure LLM communication without UI concerns.
"""

import asyncio
import threading
import time
from typing import Optional, Callable, List, Dict, Any
from dataclasses import dataclass
from enum import Enum

from libs.llm_stream import LLMClient, LLMEndpoint
from libs.logging_manager import info, error, warning


class StreamStatus(Enum):
    """Status of the streaming operation."""
    IDLE = "idle"
    STREAMING = "streaming"
    COMPLETED = "completed"
    INTERRUPTED = "interrupted"
    ERROR = "error"
    TIMEOUT = "timeout"


@dataclass
class StreamingResult:
    """Result from a streaming operation."""
    status: StreamStatus
    response_text: str
    token_count: int
    duration_seconds: float
    error: Optional[Exception] = None


class LLMStreamingService:
    """
    Pure LLM streaming service without UI dependencies.

    This service handles:
    - Communication with LLM
    - Token streaming
    - Response completion
    - Error handling
    - Timeouts and interrupts

    It does NOT handle:
    - UI updates
    - Message display
    - User interaction
    """

    def __init__(self,
                 llm_endpoint: LLMEndpoint,
                 timeout_seconds: float = 300.0,
                 log_prompts: bool = True):
        """
        Initialize the LLM streaming service.

        Args:
            llm_endpoint: LLM endpoint configuration
            timeout_seconds: Maximum time to wait for response
            log_prompts: Whether to log prompts for debugging
        """
        self.llm_endpoint = llm_endpoint
        self.timeout_seconds = timeout_seconds
        self.log_prompts = log_prompts

        # Streaming state
        self.status = StreamStatus.IDLE
        self.interrupt_event = threading.Event()

    def stream(self,
               messages: List[Dict[str, Any]],
               on_token_received: Optional[Callable[[str], None]] = None,
               on_status_change: Optional[Callable[[StreamStatus], None]] = None) -> StreamingResult:
        """
        Stream a response from the LLM.

        This is a synchronous method that blocks until streaming is complete.

        Args:
            messages: Messages to send to LLM
            on_token_received: Optional callback when a token is received (receives token text)
            on_status_change: Optional callback when streaming status changes

        Returns:
            StreamingResult with the complete response
        """
        # Reset state
        self.interrupt_event.clear()
        self._change_status(StreamStatus.STREAMING, on_status_change)

        # Track metrics
        start_time = time.time()
        token_count = 0
        current_text = ""
        final_response = ""
        complete_event = threading.Event()
        error_occurred = None

        try:
            client = LLMClient(self.llm_endpoint)

            def on_token(token: str, is_complete: bool):
                """Internal token handler."""
                nonlocal token_count, current_text, final_response

                # Check for interrupt
                if self.interrupt_event.is_set():
                    return

                if not is_complete:
                    # Accumulate the response
                    token_count += 1
                    current_text += token

                    # Notify that a token was received (pass the token for display)
                    if on_token_received:
                        try:
                            on_token_received(token)
                        except Exception as e:
                            warning("llm_streaming", f"Token callback error: {e}")
                else:
                    # Completion - we have the full response
                    final_response = token if token else current_text
                    complete_event.set()

            def on_complete(full_response: str):
                """Completion callback."""
                nonlocal final_response
                final_response = full_response
                complete_event.set()

            # Start streaming
            info("llm_streaming", f"Starting stream with {len(messages)} messages")
            client.send(
                messages,
                response_callback=on_token,
                completion_callback=on_complete
            )

            # Wait for completion, interrupt, or timeout
            timeout_occurred = False
            start_wait = time.time()

            while not complete_event.is_set():
                if self.interrupt_event.wait(0.1):
                    # User interrupted
                    info("llm_streaming", "Stream interrupted by user")
                    client.stop()
                    self._change_status(StreamStatus.INTERRUPTED, on_status_change)
                    break

                if time.time() - start_wait > self.timeout_seconds:
                    # Timeout
                    warning("llm_streaming", f"Stream timed out after {self.timeout_seconds} seconds")
                    client.stop()
                    timeout_occurred = True
                    self._change_status(StreamStatus.TIMEOUT, on_status_change)
                    break

            # Determine final status
            duration = time.time() - start_time

            if timeout_occurred:
                status = StreamStatus.TIMEOUT
            elif self.interrupt_event.is_set():
                status = StreamStatus.INTERRUPTED
            else:
                status = StreamStatus.COMPLETED
                self._change_status(StreamStatus.COMPLETED, on_status_change)

            # Return result
            return StreamingResult(
                status=status,
                response_text=final_response if final_response else current_text,
                token_count=token_count,
                duration_seconds=duration,
                error=None
            )

        except Exception as e:
            error("llm_streaming", f"Streaming error: {e}")
            self._change_status(StreamStatus.ERROR, on_status_change)

            return StreamingResult(
                status=StreamStatus.ERROR,
                response_text=current_text,
                token_count=token_count,
                duration_seconds=time.time() - start_time,
                error=e
            )
        finally:
            self._change_status(StreamStatus.IDLE, on_status_change)

    async def stream_async(self,
                          messages: List[Dict[str, Any]],
                          on_token_received: Optional[Callable[[str], None]] = None,
                          on_status_change: Optional[Callable[[StreamStatus], None]] = None) -> StreamingResult:
        """
        Async version of stream method.

        Args:
            messages: Messages to send to LLM
            on_token_received: Optional callback when any token is received
            on_status_change: Optional callback when streaming status changes

        Returns:
            StreamingResult with the complete response
        """
        # Run the synchronous stream in a thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.stream,
            messages,
            on_token_received,
            on_status_change
        )

    def interrupt(self):
        """Interrupt the current streaming operation."""
        info("llm_streaming", "Interrupt requested")
        self.interrupt_event.set()

    def _change_status(self,
                      new_status: StreamStatus,
                      callback: Optional[Callable[[StreamStatus], None]] = None):
        """Change status and notify callback."""
        self.status = new_status
        if callback:
            try:
                callback(new_status)
            except Exception as e:
                warning("llm_streaming", f"Status callback error: {e}")

    def is_streaming(self) -> bool:
        """Check if currently streaming."""
        return self.status == StreamStatus.STREAMING