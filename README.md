# Terminal AI Chat Application with LLM Integration

A comprehensive terminal-based AI chat system with llama.cpp server integration, modular UI components, and extensible architecture.

## Quick Start

```bash
# 1. Set up environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Start your llama.cpp server (separate terminal)
./server -m model.gguf --port 8080

# 3. Run the chat application
python3 simple_llm_chat.py  # Simple terminal chat
# OR
python3 llm_chat_app.py     # Full UI chat (requires proper terminal)
```

## Features

- **LLM Server Integration**: Complete llama.cpp client with SSE streaming support
- **Configurable System Prompts**: Customize AI behavior via markdown files
- **Modular UI System**: Extensible terminal UI with clean API
- **Real-time Streaming**: Server-Sent Events for token-by-token responses
- **Comprehensive Logging**: All operations logged to `logs/` directory
- **Unix Key Bindings**: Full support for terminal navigation
- **Interactive Menus**: Selection dialogs and command system

## What We've Built

We've created a complete terminal-based AI chat application from scratch with the following components:

### Core Features Implemented

- **Streaming Text Display**: Real-time text streaming with automatic scrolling
- **Multi-line Input Box**: Expandable input area (up to 1/3 of screen) with full text editing
- **Unix Key Bindings**: Complete support for:
  - `Ctrl-A` (beginning of line)
  - `Ctrl-E` (end of line)
  - `Ctrl-K` (kill to end of line)
  - `Ctrl-U` (kill entire line)
  - `Ctrl-W` (delete word backward)
  - `Alt-B` (move word backward)
  - `Alt-F` (move word forward)
- **Command History**: Navigate previous messages with up/down arrow keys
- **Color Support**: 9 predefined color themes for different message types
- **Selection Menus**: Interactive menus with arrow key navigation and multi-select support
- **Alert Dialogs**: Modal dialogs for notifications and confirmations
- **Special Commands**: '/' command system when input is empty
- **Escape Key Handling**: Context-aware ESC key actions with options menu

## Project Structure

```
cli/
├── config.json                 # Main configuration file
├── system_prompt.md           # Default system prompt
├── requirements.txt           # Python dependencies
├── venv/                      # Virtual environment
├── logs/                      # Application logs
│   └── llm_client.log        # LLM client operations log
├── base/                      # Core system components
│   ├── __init__.py
│   ├── config.py             # Configuration management
│   ├── logger.py             # Logging system
│   └── llm_client.py         # LLM server communication
├── messaging/                 # Message management system
│   ├── __init__.py
│   ├── conversation_manager.py
│   ├── message_filter.py
│   ├── filters/              # Dynamic filter modules
│   │   ├── 01_length_filter.py
│   │   ├── 02_role_filter.py
│   │   ├── 03_keyword_filter.py
│   │   ├── 04_token_limit_filter.py
│   │   └── 05_sanitization_filter.py
│   └── README.md
├── ui/                        # Modular UI system
│   ├── __init__.py
│   ├── api.py                # UI API and controller
│   ├── core.py               # Core terminal UI
│   ├── components.py         # Reusable UI components
│   └── README.md             # UI documentation
├── terminal_ui.py            # Legacy UI components
├── ai_chat_app.py           # Main application
├── test_ui.py               # UI testing
├── llm_chat_app.py          # LLM integrated chat app
├── simple_llm_chat.py       # Simple terminal LLM chat
├── test_llm_client.py       # LLM client test suite
└── example_chat.py          # Example UI application
```

### Core Components

#### Base System (`base/`)

1. **`config.py`** - Configuration Management
   - Singleton pattern for global config access
   - Auto-loads `config.json` from root directory
   - Supports nested key access (e.g., `config.get("app.name")`)
   - Creates default config if none exists
   - Methods:
     - `get(key, default)` - Get config value
     - `set(key, value)` - Set config value
     - `get_section(section)` - Get entire config section
     - `update_section(section, updates)` - Update section
     - `reload()` - Reload from file
     - `save()` - Save to file

2. **`logger.py`** - Advanced Logging System
   - Multiple log categories (SYSTEM, UI, AI, MESSAGE, FILTER, CONFIG, ERROR, etc.)
   - Rotating file handlers with size limits
   - Separate log files per category (optional)
   - Methods:
     - `log_system_event()` - System events
     - `log_ui_event()` - UI interactions
     - `log_ai_request/response()` - AI communication
     - `log_message()` - Chat messages
     - `log_filter_applied()` - Filter operations
     - `log_error()` - Error tracking
     - `log_performance()` - Performance metrics
     - `archive_logs()` - Archive old logs

#### Messaging System (`messaging/`)

3. **`conversation_manager.py`**
   - Manages conversation history between user and LLM
   - Methods:
     - `add_user_message(content)` - Add user message
     - `add_assistant_message(content)` - Add assistant message
     - `insert_message(index, role, content)` - Insert at index
     - `get_message(index)` - Get specific message
     - `get_messages_after(index)` - Get messages after index
     - `get_system_message()` - Get system prompt
     - `get_first_n_messages(n)` - Get first n messages
     - `clear_conversation()` - Clear (preserves system)

4. **`message_filter.py`**
   - Dynamic filter loading system
   - Loads filters by naming pattern (XX_name_filter.py)
   - Applies filters in numerical order
   - FilterManager methods:
     - `load_filters()` - Load from directory
     - `apply_filters(messages)` - Apply all filters
     - `add_filter(filter)` - Add runtime filter
     - `list_filters()` - List active filters

5. **Filter Modules** (`messaging/filters/`)
   - `01_length_filter.py` - Truncate long messages
   - `02_role_filter.py` - Filter by role
   - `03_keyword_filter.py` - Include/exclude keywords
   - `04_token_limit_filter.py` - Manage token limits
   - `05_sanitization_filter.py` - Remove sensitive data

#### LLM Integration (`base/llm_client.py`)

6. **LLM Client** - Complete llama.cpp server integration
   - **Features:**
     - SSE (Server-Sent Events) streaming support
     - OpenAI-compatible API endpoints
     - Automatic retry logic with exponential backoff
     - Connection health checks
     - Comprehensive logging to `logs/llm_client.log`
   - **Configuration:** Via `config.json` `llm_server` section
   - **System Prompts:** Configurable via markdown files
   - **Methods:**
     - `test_connection()` - Check server availability
     - `chat(messages, stream_callback)` - Chat completion with streaming
     - `complete(prompt, stream_callback)` - Text completion
     - `get_system_prompt()` - Get configured system prompt
     - `create_messages()` - Helper for message formatting

#### UI Components

7. **Modular UI System** (`ui/`)
   - Core UI implementation using Python's curses library
   - Components:
     - `TerminalUI` - Main UI controller
     - `TextBuffer` - Scrollable text display
     - `InputBox` - Multi-line input with Unix key bindings
     - `SelectionMenu` - Interactive menu system
     - `AlertDialog` - Modal dialogs
     - `Colors` - Color theme management

7. **`ai_chat_app.py`**
   - Main application with AI integration
   - `AIProvider` interface for pluggable backends
   - `MockAIProvider` for testing
   - Command processing (/new, /save, /load, etc.)
   - Settings management
   - Streaming response support

8. **`test_ui.py`**
   - Comprehensive UI testing
   - Demonstrates all UI features
   - Simulated AI responses

## Configuration

The application uses a `config.json` file in the root directory. Key configuration sections:

- **app**: Application name, version, debug mode
- **ui**: Color scheme, input limits, history size
- **ai**: Provider settings, model, API keys
- **llm_server**: LLM server connection and model settings
  - `host`: Server hostname (default: localhost)
  - `port`: Server port (default: 8080)
  - `endpoint`: Chat completions endpoint
  - `model`: Model name
  - `temperature`, `max_tokens`, `top_p`, `top_k`: Generation parameters
  - `system_prompt_file`: Path to system prompt markdown file
- **logging**: Log levels, file locations, rotation settings
- **messaging**: Filter settings, system prompt
- **shortcuts**: Keyboard shortcuts

### Using the Config System

```python
from base import Config

# Get config instance (singleton)
config = Config()

# Access values
app_name = config.get("app.name")
debug = config.debug_mode
log_level = config.log_level

# Update values
config.set("ai.temperature", 0.8)
config.save()
```

### Using the Logger

```python
from base import get_logger, LogCategory

# Get logger instance
logger = get_logger()

# Log different types of events
logger.log_system_event("Application started")
logger.log_ui_event("Menu opened", menu="settings")
logger.log_ai_request("Generate code", model="gpt-4")
logger.log_error(exception, context="file_loading")
logger.log_performance("query_execution", duration_ms=125.3)

# Get recent logs
recent = logger.get_recent_logs(LogCategory.ERROR, limit=50)
```

## Installation

### 1. Set up Python environment
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure LLM Server
Edit `config.json` to set your llama.cpp server details:
```json
"llm_server": {
    "host": "localhost",
    "port": 8080,
    ...
}
```

### 3. Customize System Prompt (Optional)
Edit `system_prompt.md` or create your own prompt file.

## Running

### LLM Chat Applications

#### Simple Terminal Chat (No UI)
```bash
source venv/bin/activate
python3 simple_llm_chat.py
```

#### Full UI Chat with LLM
```bash
source venv/bin/activate
python3 llm_chat_app.py
```

#### Test LLM Connection
```bash
source venv/bin/activate
python3 test_llm_client.py
```

### UI Testing
```bash
python3 test_ui.py        # Test UI components
python3 example_chat.py   # Example UI application
```

## LLM Integration

### Using the LLM Client

```python
from base import LLMClient, Message

# Initialize client (uses config.json)
client = LLMClient()

# Test connection
if client.test_connection():
    print("Connected to LLM server")

# Simple chat
messages = [
    Message("user", "Hello, how are you?")
]
response = client.chat(messages)
print(response)

# Streaming chat
def stream_callback(token):
    print(token, end="", flush=True)

response = client.chat(messages, stream_callback=stream_callback)
```

### System Prompts

System prompts are configured via markdown files:

1. **Default prompt**: `system_prompt.md`
2. **Coding assistant**: `system_prompt_coding.md`
3. **Custom prompts**: Create your own `.md` files

Configure in `config.json`:
```json
"llm_server": {
    "system_prompt_file": "system_prompt.md"
}
```

Or programmatically:
```python
config = LLMConfig(system_prompt_file="system_prompt_coding.md")
client = LLMClient(config)
```

See `SYSTEM_PROMPTS.md` for detailed documentation.

## Key Bindings

### Navigation
- `↑/↓` - Navigate command history
- `←/→` - Move cursor left/right
- `Home` / `Ctrl-A` - Move to beginning of line
- `End` / `Ctrl-E` - Move to end of line
- `Alt-B` - Move word backward
- `Alt-F` - Move word forward
- `Page Up/Down` - Scroll conversation

### Editing
- `Ctrl-K` - Delete from cursor to end of line
- `Ctrl-U` - Clear entire line
- `Ctrl-W` - Delete word backward
- `Backspace` - Delete character before cursor
- `Delete` - Delete character at cursor

### Special Keys
- `Enter` - Send message
- `ESC` - Show options menu
- `/` - Show commands (when input is empty)
- `Ctrl-C` - Exit application

## Extending the Application

The `AIChatApplication` class uses an `AIProvider` interface that can be implemented to integrate with any AI service:

```python
class MyAIProvider(AIProvider):
    def generate_response(self, prompt: str, stream_callback: Callable[[str], None]) -> str:
        # Your AI integration here
        pass
        
    def cancel_generation(self):
        # Cancel ongoing generation
        pass

# Use custom provider
app = AIChatApplication(ai_provider=MyAIProvider())
app.run()
```

## Architecture

The application follows a clean, modular architecture with separation of concerns:

### Component Hierarchy

```
AIChatApplication (Main App)
    ├── TerminalUI (UI Layer)
    │   ├── TextBuffer (Display)
    │   ├── InputBox (Input)
    │   ├── SelectionMenu (Menus)
    │   └── AlertDialog (Alerts)
    └── AIProvider (AI Layer)
        └── MockAIProvider (Testing)
```

### Design Principles

1. **Separation of Concerns**: UI logic is completely separate from application logic
2. **Pluggable AI Backend**: Abstract interface allows easy integration with any AI service
3. **Event-Driven**: Callback-based architecture for user interactions
4. **Thread-Safe**: Background threads for AI responses don't block UI
5. **No External Dependencies**: Uses only Python standard library (curses)

## Technical Implementation Details

### Key Technical Achievements

1. **Dynamic Input Box Sizing**: The input area automatically expands as you type (up to 1/3 of screen height)
2. **Proper Text Wrapping**: Multi-line text wrapping with correct cursor positioning across wrapped lines
3. **Non-blocking I/O**: 100ms timeout on input allows for responsive UI updates during streaming
4. **Scroll Management**: Automatic scrolling to bottom on new messages with manual scroll override
5. **Menu Overlays**: Centered modal menus that overlay the main UI
6. **Color Pairs**: Proper curses color pair initialization for terminal compatibility

### UI Layout

```
┌─────────────────────────────────────┐
│  Scrollable Text Area               │ <- Dynamic height
│  (Shows conversation history)       │
│  - Supports Page Up/Down            │
│  - Auto-scrolls on new messages     │
│  - Color-coded messages             │
├─────────────────────────────────────┤
│┌───────────────────────────────────┐│
││ Multi-line Input Box              ││ <- Expands up to 1/3 screen
││ (Your message here...)            ││
│└───────────────────────────────────┘│
└─────────────────────────────────────┘
```

## Requirements

- Python 3.7+
- No external dependencies (uses built-in curses library)
- Terminal with color support
- Unix-like environment (Linux, macOS, WSL)

## Next Steps for Integration

To integrate with a real AI service, implement the `AIProvider` interface:

```python
from openai import OpenAI  # Example

class OpenAIProvider(AIProvider):
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)
        
    def generate_response(self, prompt, stream_callback):
        stream = self.client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )
        
        full_response = ""
        for chunk in stream:
            if chunk.choices[0].delta.content:
                text = chunk.choices[0].delta.content
                stream_callback(text)
                full_response += text
        
        return full_response
```

## Troubleshooting

### LLM Server Connection Issues
- **Check server is running**: `curl http://localhost:8080/v1/models`
- **Verify port in config.json**: Ensure port matches your server
- **Check logs**: `tail -f logs/llm_client.log`

### UI Display Issues
- **Terminal not supported**: Use `simple_llm_chat.py` instead
- **Colors not working**: Set `TERM=xterm-256color`
- **Curses error**: Ensure terminal size is adequate

### System Prompt Not Loading
- **Check file exists**: Verify markdown file path
- **Check logs**: Look for "Loaded system prompt" in logs
- **Verify config**: Ensure `system_prompt_file` is set correctly

## Dependencies

- Python 3.7+
- requests (HTTP client)
- sseclient-py (SSE streaming)
- curses (built-in, for UI)

## License

MIT