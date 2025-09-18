#!/usr/bin/env python3
"""
UI Streaming Coordinator - Manages UI updates during LLM streaming.
"""

import time
import threading
from typing import Optional, Any, Callable
from dataclasses import dataclass

from .llm_streaming_service import StreamStatus
from libs.logging_manager import info, debug


@dataclass
class StreamingUIState:
    """State for UI during streaming."""
    message_started: bool = False
    token_count: int = 0
    last_update_time: float = 0
    update_frequency_seconds: float = 0.1  # Update UI every 100ms max
    current_message: str = ""
    spinner_frame: int = 0


class UIStreamingCoordinator:
    """
    Coordinates UI updates during LLM streaming.

    This class bridges the gap between the pure LLM streaming service
    and the UI, handling:
    - Progressive message display
    - Status updates
    - Spinner animations
    - Error display

    It receives notifications from the LLM service but manages its own
    display of the actual response text.
    """

    def __init__(self,
                 ui_controller: Any,
                 spinner_widget: Optional[Any] = None,
                 on_status_update: Optional[Callable] = None):
        """
        Initialize the UI streaming coordinator.

        Args:
            ui_controller: UI controller for display updates
            spinner_widget: Optional spinner for animations
            on_status_update: Optional callback to update status display
        """
        self.ui = ui_controller
        self.spinner = spinner_widget
        self.on_status_update = on_status_update
        self.state = StreamingUIState()
        self._response_buffer = []
        self._buffer_lock = threading.Lock()

    def begin_streaming(self):
        """Prepare UI for streaming."""
        self.state = StreamingUIState()
        self.state.last_update_time = time.time()
        self._response_buffer = []

        if self.spinner:
            self.spinner.reset()

        debug("ui_streaming", "UI prepared for streaming")

    def on_token_received(self):
        """
        Handle notification that a token was received.

        Note: This doesn't receive the actual token, just a notification.
        The UI will display whatever text is appropriate.
        """
        self.state.token_count += 1

        # Update spinner animation
        if self.spinner:
            self.spinner.advance()  # Actually advance the spinner

        # Throttle UI updates
        current_time = time.time()
        if current_time - self.state.last_update_time > self.state.update_frequency_seconds:
            self._update_display()

            # Update status bar with new spinner frame
            if self.on_status_update:
                self.on_status_update()

            self.state.last_update_time = current_time

    def on_status_change(self, status: StreamStatus):
        """Handle streaming status changes."""
        info("ui_streaming", f"Streaming status changed to: {status.value}")

        if status == StreamStatus.STREAMING:
            self._show_streaming_indicator()
        elif status == StreamStatus.COMPLETED:
            self._finalize_display()
        elif status == StreamStatus.INTERRUPTED:
            self._show_interrupted()
        elif status == StreamStatus.TIMEOUT:
            self._show_timeout()
        elif status == StreamStatus.ERROR:
            self._show_error()

    def display_response_chunk(self, text: str):
        """
        Display a chunk of response text.

        This is called separately from token notifications to actually
        show text in the UI.

        Args:
            text: Text chunk to display
        """
        with self._buffer_lock:
            self._response_buffer.append(text)

        if not self.state.message_started:
            # Start the assistant message
            self._start_assistant_message(text)
            self.state.message_started = True
        else:
            # Append to existing message
            self._append_to_message(text)

        self.state.current_message += text

    def get_current_response(self) -> str:
        """Get the current accumulated response."""
        return self.state.current_message

    def finalize_response(self, complete_text: str):
        """
        Finalize the display with the complete response.

        Args:
            complete_text: The complete response text
        """
        self.state.current_message = complete_text
        self._finalize_display()

    # Private UI update methods

    def _start_assistant_message(self, initial_text: str):
        """Start displaying an assistant message."""
        if self.ui and hasattr(self.ui, 'add_message'):
            self.ui.add_message("Assistant", initial_text, "assistant")
            self._scroll_to_bottom()
            self._draw()

    def _append_to_message(self, text: str):
        """Append text to the current message."""
        if self.ui and hasattr(self.ui, 'messages'):
            messages = self.ui.messages.messages
            if messages and messages[-1]['sender'] == 'Assistant':
                messages[-1]['text'] += text

    def _update_display(self):
        """Update the display with current state."""
        # Get buffered text
        with self._buffer_lock:
            if not self._response_buffer:
                return
            new_text = ''.join(self._response_buffer)
            self._response_buffer = []

        # Update display
        if new_text:
            if not self.state.message_started:
                self._start_assistant_message(new_text)
                self.state.message_started = True
            else:
                self._append_to_message(new_text)

            self.state.current_message += new_text
            self._scroll_to_bottom()
            self._draw()

    def _finalize_display(self):
        """Finalize the message display."""
        if self.ui and hasattr(self.ui, 'messages'):
            messages = self.ui.messages.messages
            if messages and messages[-1]['sender'] == 'Assistant':
                # Ensure final text is displayed
                messages[-1]['text'] = self.state.current_message
                self._scroll_to_bottom()
                self._draw()

        debug("ui_streaming", f"Display finalized with {self.state.token_count} tokens")

    def _show_streaming_indicator(self):
        """Show that streaming is in progress."""
        # Could update status bar or show spinner
        pass

    def _show_interrupted(self):
        """Show that streaming was interrupted."""
        if self.ui and hasattr(self.ui, 'add_message'):
            self.ui.add_message("System", "⚠️ Streaming interrupted", "warning")
            self._scroll_to_bottom()
            self._draw()

    def _show_timeout(self):
        """Show that streaming timed out."""
        if self.ui and hasattr(self.ui, 'add_message'):
            self.ui.add_message("System", "⚠️ Response timed out", "warning")
            self._scroll_to_bottom()
            self._draw()

    def _show_error(self):
        """Show that an error occurred."""
        if self.ui and hasattr(self.ui, 'add_message'):
            self.ui.add_message("System", "❌ Streaming error occurred", "error")
            self._scroll_to_bottom()
            self._draw()

    def _scroll_to_bottom(self):
        """Scroll the message view to bottom."""
        if self.ui and hasattr(self.ui, 'messages'):
            if hasattr(self.ui.messages, 'scroll_to_bottom'):
                self.ui.messages.scroll_to_bottom()

    def _draw(self):
        """Draw the UI."""
        if self.ui:
            try:
                self.ui.draw()
                if hasattr(self.ui, 'stdscr'):
                    self.ui.stdscr.refresh()
            except:
                # Ignore curses errors
                pass