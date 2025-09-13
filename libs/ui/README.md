# Terminal UI Module

A modular, extensible terminal UI system for AI chat applications with a clean API interface.

## Overview

This UI module provides a complete terminal interface solution with:
- **Clean API abstraction** - No direct curses interaction needed
- **Extensible configuration** - Customize colors, keybindings, and behavior
- **Thread-safe operation** - UI runs in separate thread with event queue
- **Component-based architecture** - Reusable, self-contained components

## Architecture

```
ui/
├── api.py        # Public API interface (UIController, UIConfig, etc.)
├── core.py       # Core terminal UI implementation (curses handling)
├── components.py # Reusable UI components (TextBuffer, InputBox, etc.)
└── __init__.py   # Module exports
```

### Layers

1. **API Layer** (`api.py`)
   - `UIController` - Main controller class
   - `UIConfig` - Configuration dataclass
   - Event system for communication
   - Thread-safe message queue

2. **Core Layer** (`core.py`)
   - `TerminalUI` - Curses management
   - Rendering and input handling
   - Layout management

3. **Components Layer** (`components.py`)
   - `TextBuffer` - Scrollable message display
   - `InputBox` - Multi-line input with editing
   - `SelectionMenu` - Interactive menus
   - `AlertDialog` - Modal alerts

## Quick Start

### Basic Usage

```python
from ui import UIController, UIConfig, MessageType, StatusType

# Create and configure UI
config = UIConfig(
    title="My AI Assistant",
    show_timestamps=True
)

controller = UIController(config)

# Start the UI
controller.start()

# Display messages
controller.display_user_message("Hello AI!")
controller.display_assistant_message("Hello! How can I help?")

# Update status
controller.show_thinking_indicator()
# ... do work ...
controller.clear_status()

# Wait for UI to close
controller.wait()
```

### With Event Handling

```python
from ui import UIController, UIConfig, UIEventHandler

class MyEventHandler(UIEventHandler):
    def on_user_input(self, text: str, metadata=None):
        print(f"User said: {text}")
        # Process input and respond
        
    def on_command(self, command: str, args: list):
        if command == "help":
            # Show help
            pass
        elif command == "exit":
            # Exit application
            pass
            
    def on_cancel(self):
        print("User pressed ESC")

# Create UI with handler
handler = MyEventHandler()
controller = UIController(event_handler=handler)
controller.start()
```

## Configuration

### UIConfig Options

```python
config = UIConfig(
    # Display settings
    title="AI Chat",
    show_timestamps=False,
    show_status=True,
    max_input_height_ratio=0.33,
    
    # Color scheme (use color names or 256-color codes)
    color_scheme={
        'user': 'cyan',
        'assistant': 'green',
        'system': 'yellow',
        'error': 'red',
        'status': 147,  # Periwinkle
        'input_border': 'white'
    },
    
    # Status messages
    status_messages={
        StatusType.IDLE: "Ready",
        StatusType.THINKING: "AI is thinking...",
        StatusType.GENERATING: "Generating response..."
    },
    
    # Keybindings
    keybindings={
        'submit': 'enter',
        'cancel': 'esc',
        'commands': '/'
    },
    
    # Features
    enable_256_colors=True,
    auto_scroll=True,
    wrap_text=True,
    history_size=100
)
```

## API Reference

### UIController

Main controller class for the UI.

#### Methods

##### Display Methods
```python
# Display messages
controller.display_message(content, message_type, metadata)
controller.display_user_message(content)
controller.display_assistant_message(content)
controller.stream_assistant_message(token)

# Status updates
controller.update_status(status_type, custom_text)
controller.show_thinking_indicator()
controller.show_generating_indicator()
controller.clear_status()

# Dialogs
controller.show_menu(title, options, allow_multiple)
controller.show_alert(title, message)

# Control
controller.clear_screen()
controller.set_input_text(text)
```

##### Lifecycle Methods
```python
controller.start()     # Start the UI
controller.stop()      # Stop the UI
controller.wait()      # Wait for UI to finish
```

##### Data Methods
```python
history = controller.get_message_history()
inputs = controller.get_input_history()
```

### Message Types

```python
class MessageType(Enum):
    USER        # User messages
    ASSISTANT   # AI responses
    SYSTEM      # System messages
    ERROR       # Error messages
    WARNING     # Warnings
    INFO        # Information
    SUCCESS     # Success messages
    DEBUG       # Debug output
```

### Status Types

```python
class StatusType(Enum):
    IDLE        # Ready for input
    THINKING    # AI is processing
    GENERATING  # AI is generating response
    ERROR       # Error state
    WARNING     # Warning state
    SUCCESS     # Success state
    CUSTOM      # Custom status text
```

## Advanced Usage

### Custom Color Schemes

```python
# Dark theme
dark_config = UIConfig(
    color_scheme={
        'user': 'blue',
        'assistant': 'green',
        'system': 'grey',
        'error': 'red',
        'status': 'cyan',
        'input_border': 'grey'
    }
)

# High contrast
high_contrast = UIConfig(
    color_scheme={
        'user': 'white',
        'assistant': 'yellow',
        'system': 'cyan',
        'error': 'red',
        'status': 'magenta',
        'input_border': 'white'
    }
)
```

### Streaming Responses

```python
def stream_ai_response(prompt):
    controller.show_thinking_indicator()
    
    # Start streaming
    controller.display_message("AI: ", MessageType.ASSISTANT)
    
    for token in ai_model.generate(prompt):
        controller.stream_assistant_message(token)
    
    controller.clear_status()
```

### Custom Commands

```python
class CommandHandler(UIEventHandler):
    def on_command(self, command: str, args: list):
        commands = {
            'clear': self.clear_screen,
            'save': self.save_conversation,
            'load': self.load_conversation,
            'model': self.switch_model,
            'help': self.show_help
        }
        
        if command in commands:
            commands[command](args)
        else:
            controller.display_message(
                f"Unknown command: {command}",
                MessageType.ERROR
            )
```

### Menu Integration

```python
def show_model_menu():
    controller.show_menu(
        "Select AI Model",
        ["GPT-4", "Claude", "Llama", "Gemini"],
        allow_multiple=False
    )

class MenuHandler(UIEventHandler):
    def on_menu_select(self, selections):
        model = selections[0]
        controller.display_message(
            f"Switched to {model}",
            MessageType.SUCCESS
        )
```

## Keyboard Shortcuts

Default keybindings (customizable via config):

### Text Editing
- `Enter` - Send message
- `Ctrl+A` - Move to beginning of line
- `Ctrl+E` - Move to end of line
- `Ctrl+K` - Delete to end of line
- `Ctrl+U` - Clear line
- `Ctrl+W` - Delete word backward
- `Alt+B` - Move word backward
- `Alt+F` - Move word forward

### Navigation
- `↑/↓` - Navigate history
- `←/→` - Move cursor
- `Page Up/Down` - Scroll messages

### Special
- `ESC` - Cancel/Options
- `/` - Commands (when input empty)

## Thread Safety

The UI controller is thread-safe and runs the UI in a separate thread:

```python
# Safe to call from any thread
controller.display_message("Message from thread", MessageType.INFO)
controller.update_status(StatusType.THINKING)

# UI events are queued and processed in order
for i in range(10):
    controller.display_message(f"Message {i}", MessageType.INFO)
```

## Examples

### Complete Chat Application

```python
from ui import UIController, UIConfig, UIEventHandler, MessageType, StatusType
import ai_model  # Your AI integration

class ChatApp(UIEventHandler):
    def __init__(self):
        self.config = UIConfig(
            title="AI Chat Assistant",
            show_timestamps=True
        )
        self.ui = UIController(self.config, self)
        self.ai = ai_model.Model()
        
    def on_user_input(self, text: str, metadata=None):
        # Display user message
        self.ui.display_user_message(text)
        
        # Show thinking
        self.ui.show_thinking_indicator()
        
        # Get AI response
        response = self.ai.generate(text)
        
        # Display response
        self.ui.display_assistant_message(response)
        self.ui.clear_status()
        
    def on_command(self, command: str, args: list):
        if command == "exit":
            self.ui.stop()
        elif command == "clear":
            self.ui.clear_screen()
        elif command == "help":
            self.show_help()
            
    def show_help(self):
        help_text = """
        Commands:
        /help  - Show this help
        /clear - Clear screen
        /exit  - Exit application
        """
        self.ui.display_message(help_text, MessageType.INFO)
        
    def run(self):
        self.ui.start()
        self.ui.wait()

if __name__ == "__main__":
    app = ChatApp()
    app.run()
```

## Testing

```python
# Test UI components independently
from ui.components import InputBox, TextBuffer

# Test input handling
input_box = InputBox()
input_box.insert_char('H')
input_box.insert_char('i')
assert input_box.text == "Hi"

# Test text buffer
buffer = TextBuffer()
buffer.add_line("Line 1")
buffer.add_line("Line 2")
assert len(buffer.lines) == 2
```

## Troubleshooting

### Colors not working
- Ensure terminal supports 256 colors: `echo $TERM`
- Set environment: `export TERM=xterm-256color`

### Unicode issues
- Set locale: `export LANG=en_US.UTF-8`
- Disable unicode in config: `enable_unicode=False`

### Performance
- Limit history: `config.history_size=100`
- Reduce buffer: `text_buffer.max_lines=1000`

## License

MIT