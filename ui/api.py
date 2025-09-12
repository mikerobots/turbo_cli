"""
UI API Module - Public interface for controlling the terminal UI

This module provides a clean, high-level API for interacting with the terminal UI
without needing to understand the underlying curses implementation.
"""

from typing import Optional, Callable, List, Dict, Any, Tuple
from enum import Enum, auto
from dataclasses import dataclass, field
import threading
import queue
from abc import ABC, abstractmethod


class MessageType(Enum):
    """Types of messages that can be displayed"""
    USER = auto()
    ASSISTANT = auto()
    SYSTEM = auto()
    ERROR = auto()
    WARNING = auto()
    INFO = auto()
    SUCCESS = auto()
    DEBUG = auto()


class StatusType(Enum):
    """Types of status messages"""
    IDLE = auto()
    THINKING = auto()
    GENERATING = auto()
    ERROR = auto()
    WARNING = auto()
    SUCCESS = auto()
    CUSTOM = auto()


@dataclass
class UIConfig:
    """Configuration for the UI"""
    # Display settings
    title: str = "AI Chat Terminal"
    show_timestamps: bool = False
    show_status: bool = True
    max_input_height_ratio: float = 0.33  # Max 1/3 of screen
    
    # Colors (can be color names or numbers for 256-color terminals)
    color_scheme: Dict[str, Any] = field(default_factory=lambda: {
        'user': 'cyan',
        'assistant': 'green',
        'system': 'yellow',
        'error': 'red',
        'warning': 'yellow',
        'info': 'blue',
        'success': 'green',
        'status': 147,  # Periwinkle for 256-color terminals
        'input_border': 'white',
        'header': 'blue'
    })
    
    # Status messages
    status_messages: Dict[StatusType, str] = field(default_factory=lambda: {
        StatusType.IDLE: "Ready • Type your message and press Enter • '/' for commands",
        StatusType.THINKING: "AI is thinking...",
        StatusType.GENERATING: "AI is generating response...",
        StatusType.ERROR: "Error occurred • Ready for new message",
        StatusType.WARNING: "Warning • Continue with caution",
        StatusType.SUCCESS: "Success • Ready for next command"
    })
    
    # Keybindings (can be customized)
    keybindings: Dict[str, str] = field(default_factory=lambda: {
        'submit': 'enter',
        'history_up': 'up',
        'history_down': 'down',
        'cancel': 'esc',
        'commands': '/',
        'clear_line': 'ctrl+u',
        'kill_to_end': 'ctrl+k',
        'beginning': 'ctrl+a',
        'end': 'ctrl+e',
        'delete_word': 'ctrl+w'
    })
    
    # Feature flags
    enable_mouse: bool = False
    enable_unicode: bool = True
    enable_256_colors: bool = True
    auto_scroll: bool = True
    wrap_text: bool = True
    
    # Callbacks configuration
    command_prefix: str = "/"
    history_size: int = 100


class UIEvent:
    """Base class for UI events"""
    pass


@dataclass
class MessageEvent(UIEvent):
    """Event for displaying a message"""
    content: str
    message_type: MessageType
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class StatusEvent(UIEvent):
    """Event for updating status"""
    status_type: StatusType
    custom_text: Optional[str] = None


@dataclass
class InputEvent(UIEvent):
    """Event for user input"""
    text: str
    metadata: Optional[Dict[str, Any]] = None


class UIEventHandler(ABC):
    """Abstract base class for handling UI events"""
    
    @abstractmethod
    def on_user_input(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        """Handle user input submission"""
        pass
    
    @abstractmethod
    def on_command(self, command: str, args: List[str]):
        """Handle slash commands"""
        pass
    
    @abstractmethod
    def on_cancel(self):
        """Handle cancel/escape action"""
        pass
    
    def on_menu_select(self, selection: List[str]):
        """Handle menu selection"""
        pass
    
    def on_error(self, error: Exception):
        """Handle errors"""
        pass


class UIController:
    """
    Main API controller for the terminal UI.
    
    This class provides a high-level interface for controlling the UI
    without directly interacting with curses or terminal specifics.
    """
    
    def __init__(self, config: Optional[UIConfig] = None, event_handler: Optional[UIEventHandler] = None):
        """
        Initialize the UI controller.
        
        Args:
            config: UI configuration
            event_handler: Handler for UI events
        """
        self.config = config or UIConfig()
        self.event_handler = event_handler
        self._ui = None
        self._ui_thread = None
        self._event_queue = queue.Queue()
        self._running = False
        self._lock = threading.Lock()
        
        # Message history
        self._message_history = []
        self._input_history = []
        
    def start(self):
        """Start the UI in a separate thread"""
        if self._running:
            raise RuntimeError("UI is already running")
            
        self._running = True
        self._ui_thread = threading.Thread(target=self._run_ui, daemon=True)
        self._ui_thread.start()
        
        # Wait for UI to initialize
        import time
        time.sleep(0.1)
        
    def stop(self):
        """Stop the UI"""
        self._running = False
        if self._ui:
            self._ui.stop()
        if self._ui_thread:
            self._ui_thread.join(timeout=1)
            
    def display_message(self, content: str, message_type: MessageType = MessageType.INFO, 
                       metadata: Optional[Dict[str, Any]] = None):
        """
        Display a message in the chat feed.
        
        Args:
            content: Message content
            message_type: Type of message
            metadata: Optional metadata (e.g., timestamp, sender info)
        """
        event = MessageEvent(content, message_type, metadata)
        self._event_queue.put(event)
        
        # Store in history
        with self._lock:
            self._message_history.append({
                'content': content,
                'type': message_type,
                'metadata': metadata
            })
            
    def display_user_message(self, content: str):
        """Convenience method to display a user message"""
        self.display_message(f"You: {content}", MessageType.USER)
        
    def display_assistant_message(self, content: str):
        """Convenience method to display an assistant message"""
        self.display_message(f"AI: {content}", MessageType.ASSISTANT)
        
    def stream_assistant_message(self, token: str):
        """Stream a token of the assistant's response"""
        # This would be handled specially for smooth streaming
        self.display_message(token, MessageType.ASSISTANT, {'streaming': True})
        
    def update_status(self, status_type: StatusType = StatusType.IDLE, custom_text: Optional[str] = None):
        """
        Update the status display.
        
        Args:
            status_type: Type of status
            custom_text: Custom status text (overrides default)
        """
        event = StatusEvent(status_type, custom_text)
        self._event_queue.put(event)
        
    def show_thinking_indicator(self):
        """Show that the AI is thinking"""
        self.update_status(StatusType.THINKING)
        
    def show_generating_indicator(self):
        """Show that the AI is generating a response"""
        self.update_status(StatusType.GENERATING)
        
    def clear_status(self):
        """Clear the status (return to idle)"""
        self.update_status(StatusType.IDLE)
        
    def show_menu(self, title: str, options: List[str], allow_multiple: bool = False) -> None:
        """
        Display a selection menu.
        
        Args:
            title: Menu title
            options: List of options
            allow_multiple: Allow multiple selections
        """
        if self._ui:
            self._ui.show_menu(title, options, allow_multiple)
            
    def show_alert(self, title: str, message: str):
        """
        Display an alert dialog.
        
        Args:
            title: Alert title
            message: Alert message
        """
        if self._ui:
            self._ui.show_alert(title, message)
            
    def clear_screen(self):
        """Clear the message display area"""
        if self._ui:
            self._ui.text_buffer.lines.clear()
            self._ui.text_buffer.scroll_offset = 0
            
    def get_message_history(self) -> List[Dict[str, Any]]:
        """Get the message history"""
        with self._lock:
            return self._message_history.copy()
            
    def get_input_history(self) -> List[str]:
        """Get the input history"""
        with self._lock:
            return self._input_history.copy()
            
    def set_input_text(self, text: str):
        """Set the current input text"""
        if self._ui and self._ui.input_box:
            self._ui.input_box.text = text
            self._ui.input_box.cursor_pos = len(text)
            
    def focus_input(self):
        """Focus the input box"""
        # This is generally automatic in terminal UIs
        pass
        
    def _run_ui(self):
        """Run the UI in a separate thread"""
        from .core import TerminalUI
        
        self._ui = TerminalUI()
        self._setup_ui_callbacks()
        self._apply_config()
        
        # Start event processing thread
        event_thread = threading.Thread(target=self._process_events, daemon=True)
        event_thread.start()
        
        try:
            self._ui.run()
        finally:
            self._running = False
            
    def _setup_ui_callbacks(self):
        """Set up UI callbacks"""
        if not self._ui:
            return
            
        def on_submit(text: str):
            with self._lock:
                self._input_history.append(text)
            if self.event_handler:
                # Check for commands
                if text.startswith(self.config.command_prefix):
                    parts = text[len(self.config.command_prefix):].split()
                    if parts:
                        command = parts[0]
                        args = parts[1:]
                        self.event_handler.on_command(command, args)
                else:
                    self.event_handler.on_user_input(text)
                    
        def on_slash():
            if self.event_handler:
                # Show command menu
                self.show_menu("Commands", [
                    "/help - Show help",
                    "/clear - Clear screen",
                    "/exit - Exit application"
                ])
                
        def on_escape():
            if self.event_handler:
                self.event_handler.on_cancel()
                
        def on_menu_select(items):
            if self.event_handler and items:
                selections = [item.value for item in items]
                self.event_handler.on_menu_select(selections)
                
        self._ui.on_submit = on_submit
        self._ui.on_slash_command = on_slash
        self._ui.on_escape = on_escape
        self._ui.on_menu_select = on_menu_select
        
    def _apply_config(self):
        """Apply configuration to the UI"""
        if not self._ui:
            return
            
        # Set initial status
        if self.config.show_status:
            status_text = self.config.status_messages.get(StatusType.IDLE, "Ready")
            self._ui.set_status(status_text)
            
        # Additional configuration would be applied here
        
    def _process_events(self):
        """Process events from the queue"""
        while self._running:
            try:
                event = self._event_queue.get(timeout=0.1)
                
                if isinstance(event, MessageEvent):
                    self._handle_message_event(event)
                elif isinstance(event, StatusEvent):
                    self._handle_status_event(event)
                    
            except queue.Empty:
                continue
                
    def _handle_message_event(self, event: MessageEvent):
        """Handle a message event"""
        if not self._ui:
            return
            
        # Map message type to color
        from .core import Colors
        color_map = {
            MessageType.USER: Colors.INPUT,
            MessageType.ASSISTANT: Colors.SUCCESS,
            MessageType.SYSTEM: Colors.WARNING,
            MessageType.ERROR: Colors.ERROR,
            MessageType.WARNING: Colors.WARNING,
            MessageType.INFO: Colors.DEFAULT,
            MessageType.SUCCESS: Colors.SUCCESS,
            MessageType.DEBUG: Colors.HEADER
        }
        
        color = color_map.get(event.message_type, Colors.DEFAULT)
        
        # Handle streaming messages specially
        if event.metadata and event.metadata.get('streaming'):
            # For streaming, we append to the current line
            self._ui.add_message(event.content, color)
        else:
            self._ui.add_message(event.content, color)
            
    def _handle_status_event(self, event: StatusEvent):
        """Handle a status event"""
        if not self._ui or not self.config.show_status:
            return
            
        if event.custom_text:
            self._ui.set_status(event.custom_text)
        else:
            status_text = self.config.status_messages.get(event.status_type, "")
            self._ui.set_status(status_text)
            
    def wait(self):
        """Wait for the UI to finish"""
        if self._ui_thread:
            self._ui_thread.join()