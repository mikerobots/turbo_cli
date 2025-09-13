# Library Modules

This directory contains reusable library modules that provide core functionality for the CLI application. Each module follows a consistent API pattern with a clean public interface.

## Module Structure Pattern

Each library follows the same organizational pattern:
```
module_name/
├── api.py          # Public API - clean, simple interface
├── __init__.py     # Package exports (re-exports from api.py)
└── base/           # Internal implementation details
    └── *.py        # Implementation files
```

## Available Libraries

### 1. `llm_stream` - LLM Streaming Communication
**Purpose**: Simplified streaming communication with LLM servers via Server-Sent Events (SSE).

**Key Features**:
- Simple send/receive pattern with callbacks
- Connection status monitoring
- Streaming response handling with completion notification
- Support for both synchronous and asynchronous operations

**Basic Usage**:
```python
from libs.llm_stream import send, stream, LLMEndpoint

# Simple one-shot query
response = send("What is 2+2?")

# Streaming with callback
def on_token(token: str, is_complete: bool):
    print(token, end="" if not is_complete else "\n")
    if is_complete:
        print("Stream finished!")

stream("Tell me a story", on_token)
```

**Main Components**:
- `LLMClient` - Core client with callback-based responses
- `send()` - Simple synchronous send
- `stream()` - Stream with callbacks
- `ConnectionStatus` - Connection state enum
- `LLMResponse` - Response metadata

---

### 2. `messaging` - Message Management System
**Purpose**: Manages conversation history and applies message filters for LLM interactions.

**Key Features**:
- Conversation history management
- Dynamic message filtering system
- System prompt handling
- Message validation and formatting

**Basic Usage**:
```python
from libs.messaging import create_conversation, apply_filters

# Create a conversation
convo = create_conversation("You are a helpful assistant")
convo.add_user_message("Hello!")
convo.add_assistant_message("Hi there!")

# Apply filters to messages
filtered = apply_filters(convo.get_messages())
```

**Main Components**:
- `ConversationManager` - Manages conversation state
- `FilterManager` - Applies message filters
- `MessageFilter` - Base class for custom filters
- Built-in filters for length, role, keywords, tokens, sanitization

---

### 3. `response_parser` - LLM Response Parser
**Purpose**: Parses LLM responses to separate narrative text from tool calls.

**Key Features**:
- Format-specific parsing (Qwen, OpenAI, Anthropic)
- Handles streaming/partial responses
- Clean separation of text and tool calls
- Robust error handling

**Basic Usage**:
```python
from libs.response_parser import parse_response, is_tool_response

response = "Let me calculate. <tool_call>{'function': 'calc', 'parameters': {'x': 5}}</tool_call>"

if is_tool_response(response, 'qwen'):
    parsed = parse_response(response, 'qwen')
    print(parsed.text)  # "Let me calculate."
    print(parsed.tool_calls)  # [ToolCall(function='calc', parameters={'x': 5})]
```

**Main Components**:
- `parse_response()` - Parse complete responses
- `is_tool_response()` - Check if response contains tools
- `extract_tool_calls()` - Extract just the tool calls
- Format-specific parsers (Qwen, more coming)

---

### 4. `system_prompt` - System Prompt Compilation
**Purpose**: Compiles system prompts with tool definitions for different LLM formats.

**Key Features**:
- LLM-specific formatters (Qwen, OpenAI, Anthropic, Llama)
- Tool integration in prompts
- Profile-based prompt management
- Additional context injection

**Basic Usage**:
```python
from libs.system_prompt import compile_prompt

# Compile prompt with tools
prompt = compile_prompt(
    system_prompt_file="coding.md",
    tool_tags=['base', 'developer'],
    tool_format='openai',
    additional_context="Focus on Python"
)
```

**Main Components**:
- `SystemPromptManager` - Manages prompt compilation
- `compile_prompt()` - Convenience function
- Format-specific formatters for each LLM type
- Support for custom prompt profiles

---

### 5. `tools` - Tool System for Function Calling
**Purpose**: Comprehensive tool system supporting multiple LLM formats with 12+ built-in tools.

**Key Features**:
- Dynamic tool loading from definitions
- Multi-LLM format support (Qwen, OpenAI, Anthropic, Llama)
- Tag-based tool filtering
- Async execution support
- Parameter validation

**Built-in Tools**:
- **File Operations**: `read_file`, `write_file`, `replace`, `glob`
- **Search**: `search_file_content`, `list_directory`
- **Web**: `web_fetch` (fetch and process web content)
- **System**: `run_shell_command`
- **Utilities**: `calculate`, `save_memory`, `todo_write`
- **Batch**: `read_many_files`

**Basic Usage**:
```python
from libs.tools import ToolsManager

# Initialize manager
manager = ToolsManager(format_type='openai')

# List available tools
tools = manager.list_tools(tags=['developer'])

# Execute a tool
result = await manager.execute_tool('read_file', {
    'file_path': '/path/to/file.txt'
})

# Format tools for LLM
tools_json = manager.to_openai_format()
```

**Creating Custom Tools**:
```python
from libs.tools import Tool, Parameter

class MyTool(Tool):
    def get_name(self) -> str:
        return "my_tool"

    def get_description(self) -> str:
        return "Description of tool"

    async def execute(self, **kwargs) -> Any:
        # Implementation
        return {"result": "success"}
```

---

### 6. `ui` - Terminal UI Components
**Purpose**: Modular terminal UI system using Python's curses library.

**Key Features**:
- Event-driven architecture
- Scrollable text display with color support
- Multi-line input with Unix key bindings
- Interactive menus and dialogs
- Status indicators and progress display

**Basic Usage**:
```python
from libs.ui import UIController, UIConfig, UIEventHandler

class MyApp(UIEventHandler):
    def on_input_submitted(self, text: str):
        # Handle user input
        self.ui.add_message("user", text)

    def on_menu_selected(self, option: str):
        # Handle menu selection
        pass

# Create and run UI
config = UIConfig(title="My App")
app = MyApp()
ui = UIController(config, app)
ui.run()
```

**Main Components**:
- `UIController` - Main UI controller
- `UIConfig` - UI configuration
- `UIEventHandler` - Event handler interface
- `MessageType` - Message type enum
- `StatusType` - Status indicator types

**Key Bindings**:
- **Navigation**: `↑/↓` (history), `PgUp/PgDn` (scroll)
- **Editing**: `Ctrl-A/E` (line start/end), `Ctrl-K/U` (kill line)
- **Word Movement**: `Alt-B/F` (word back/forward)
- **Special**: `ESC` (menu), `/` (commands)

---

### 7. `config_manager` - Configuration Management
**Purpose**: Typed configuration management with validation, watchers, and multiple format support.

**Key Features**:
- Typed accessors for safe value retrieval
- Configuration validation with custom validators
- Watch for configuration changes
- Section-based configuration management
- Export/import functionality
- Default value support

**Basic Usage**:
```python
from libs.config_manager import ConfigManager, load_config

# Load configuration
config = load_config()  # Auto-detects config.json

# Typed access
port = config.get_int("llm_server.port", default=8080)
debug = config.get_bool("app.debug", default=False)

# Get entire section
llm_config = config.get_section("llm_server")

# Update and save
config.set("app.name", "My App")
config.save()

# Add validation
config.add_validator("port", lambda x: 1 <= x <= 65535)

# Watch for changes
config.watch(lambda: print("Config changed!"))
```

**Main Components**:
- `ConfigManager` - Main configuration manager class
- `load_config()` - Load configuration from file
- `create_config()` - Create new config with defaults
- `ConfigValue` - Typed configuration value with metadata
- Typed accessors: `get_str()`, `get_int()`, `get_bool()`, `get_list()`, `get_dict()`

---

### 8. `response_validator` - Tool Call Validation
**Purpose**: Validates LLM response tool calls against available tools before execution.

**Key Features**:
- Validates tool existence and parameters
- Type checking with auto-fix capability
- Constraint validation (min/max, enum, etc.)
- Multiple validation levels (strict, normal, lenient)
- Detailed error reporting
- Parameter fixing and default value injection

**Basic Usage**:
```python
from libs.response_validator import ResponseValidator, validate_response
from libs.common_types import Response, ToolCall
from libs.tools import ToolsManager

# Validate a response
manager = ToolsManager()
validator = ResponseValidator(manager)

response = Response(
    text="I'll calculate that",
    tool_calls=[
        ToolCall(function="calculate", parameters={"expression": "2+2"})
    ]
)

result = validator.validate(response)
if not result.is_valid:
    print(result.get_error_summary())

# Auto-fix issues
fixed_response, fixes = fix_tool_calls(response, manager)
```

**Main Components**:
- `ResponseValidator` - Main validation class
- `ValidationLevel` - Strictness levels (STRICT, NORMAL, LENIENT)
- `ValidationResult` - Detailed validation results
- `validate_response()` - Convenience function
- `fix_tool_calls()` - Auto-fix common issues

---

### 9. `logging_manager` - Typed Logging System
**Purpose**: Centralized logging management with typed log files organized by keys.

**Key Features**:
- Type-based log organization (each key creates a separate log file)
- Multiple log level support (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Log rotation based on file size
- Custom formatter support
- Batch operations (clear all, reset all)
- Context manager support

**Basic Usage**:
```python
from libs.logging_manager import create_logger, info, error, LogLevel

# Create a typed logger
logger = create_logger("database")
logger = create_logger("api", level=LogLevel.DEBUG)

# Log messages to specific log files
info("database", "Connection established", host="localhost", port=5432)
error("api", "Request failed", status_code=404, endpoint="/users")

# The above creates:
# - logs/database.log
# - logs/api.log
```

**Advanced Features**:
```python
from libs.logging_manager import (
    init, rotate_log, clear_all_logs, reset_all, create_custom_formatter
)

# Initialize with custom settings
init(logs_dir="logs", default_level=LogLevel.DEBUG)

# Custom formatting
formatter = create_custom_formatter(
    fmt='[%(levelname)s] %(asctime)s | %(message)s',
    datefmt='%H:%M:%S'
)
create_logger("custom", formatter=formatter)

# Log rotation
rotate_log("api", max_size_mb=10)

# Batch operations
clear_all_logs()  # Clear all log files
reset_all()       # Reset entire logging system
```

**Main Components**:
- `LoggingManager` - Core manager class
- `create_logger()` - Create typed logger
- `log/debug/info/warning/error/critical()` - Log at different levels
- `rotate_log()` - Rotate large log files
- `clear_all_logs()` - Clear all logs
- `reset_all()` - Reset logging system

---

## Integration Example

Here's how these libraries work together:

```python
from libs.llm_stream import LLMClient, LLMEndpoint
from libs.messaging import create_conversation
from libs.tools import ToolsManager
from libs.response_parser import parse_response
from libs.system_prompt import compile_prompt

# Set up components
endpoint = LLMEndpoint(host="localhost", port=8080)
client = LLMClient(endpoint)
conversation = create_conversation()
tools = ToolsManager(format_type='openai')

# Compile system prompt with tools
system_prompt = compile_prompt(
    system_prompt_file="coding.md",
    tool_tags=['developer'],
    tool_format='openai'
)

# Send message with tool support
conversation.add_user_message("Read the config.json file")
messages = conversation.get_messages()

# Get response
response = client.send_sync(messages)

# Parse for tool calls
parsed = parse_response(response, 'openai')
if parsed.has_tool_calls:
    for tool_call in parsed.tool_calls:
        result = await tools.execute_tool(
            tool_call.function,
            tool_call.parameters
        )
        conversation.add_assistant_message(str(result))
```

## Design Principles

1. **Clean API Surface**: Each module exposes a simple, intuitive API through `api.py`
2. **Implementation Hiding**: Complex logic is in `base/` subdirectories
3. **Consistent Patterns**: All modules follow the same structure
4. **Type Safety**: Proper type hints throughout
5. **Async Support**: Tools and operations support async execution
6. **Format Agnostic**: Support for multiple LLM formats
7. **Extensibility**: Easy to add new tools, filters, parsers, etc.

## Adding New Libraries

To add a new library module:

1. Create the directory structure:
```bash
mkdir -p libs/my_module/base
```

2. Create `api.py` with the public interface:
```python
"""
My Module - Brief description

Detailed description of functionality.
"""

from .base.implementation import InternalClass

def public_function():
    """Public API function"""
    pass

__all__ = ['public_function']
```

3. Create `__init__.py` to re-export from api:
```python
"""My Module"""
from .api import *
```

4. Implement internals in `base/` directory

5. Add documentation to this README

## Testing

Each library has test scripts in the `tmp/` directory:
- `test_simplified_llm.py` - Test LLM streaming
- `test_new_tools.py` - Test tool system
- `test_response_parser.py` - Test response parsing
- `test_system_prompt.py` - Test prompt compilation
- `test_logging_manager.py` - Test logging manager
- And more...

## Dependencies

Most libraries have minimal dependencies:
- Standard library modules (json, asyncio, pathlib, etc.)
- `requests` for HTTP operations
- `sseclient-py` for SSE streaming (optional)
- No heavy external dependencies

## License

All library modules are part of the main CLI application and follow the same MIT license.