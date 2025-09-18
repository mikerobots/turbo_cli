# Terminal AI Chat Application

A modular, extensible terminal-based AI chat system with streaming LLM support, built-in tools, and customizable prompts.

## Features

- 🚀 **Streaming LLM Communication** - Real-time SSE streaming with callback-based responses
- 🛠️ **12+ Built-in Tools** - File operations, web fetching, shell commands, and more
- 🎨 **Terminal UI** - Full-featured terminal interface with Unix key bindings
- 📝 **Prompt Profiles** - Pre-configured modes (Chat, Coding, Research, Creative, Technical)
- 🔧 **Modular Architecture** - Clean library structure with consistent API patterns
- 🔄 **Multi-LLM Support** - Works with Qwen, OpenAI, Anthropic, and Llama formats

## Quick Start

```bash
# 1. Set up environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Start your llama.cpp server (separate terminal)
./server -m model.gguf --port 8080

# 3. Run the chat application
python3 bin/simple_llm_chat.py  # Simple terminal chat
python3 bin/llm_chat_app.py     # Full UI chat
```

## Project Structure

```
cli/
├── bin/                    # Executable applications
│   ├── example_chat.py    # Example UI chat app
│   ├── llm_chat_app.py    # Full LLM chat with UI
│   └── simple_llm_chat.py # Simple terminal chat
├── libs/                   # Library modules
│   ├── common_types/       # Shared data types
│   ├── llm_stream/         # LLM streaming communication
│   ├── messaging/          # Message management & filters
│   ├── response_parser/    # LLM response parsing
│   ├── system_prompt/      # Prompt compilation system
│   ├── tools/              # Tool system (12+ tools)
│   ├── ui/                 # Terminal UI components
│   └── README.md           # Library documentation
├── base/                   # Core components
│   ├── config.py           # Configuration management
│   ├── logger.py           # Logging system
│   └── llm_manager.py      # LLM profile manager
├── prompts/                # System prompts
│   ├── chat.md             # Chat mode
│   ├── coding.md           # Coding mode
│   ├── research.md         # Research mode
│   ├── creative.md         # Creative mode
│   ├── technical.md        # Technical mode
│   └── system_prompt.md    # Default prompt
├── design/                 # Architecture documentation
├── tmp/                    # Test scripts
├── logs/                   # Application logs
├── config.json             # Configuration file
└── requirements.txt        # Python dependencies
```

## Library Modules

Each library in `libs/` follows a consistent API pattern. See [libs/README.md](libs/README.md) for detailed documentation.

### Key Libraries

- **`llm_stream`** - Simplified LLM communication with streaming
- **`tools`** - Extensible tool system for function calling
- **`messaging`** - Conversation management and filtering
- **`ui`** - Terminal UI with event-driven architecture
- **`response_parser`** - Parse LLM responses and extract tool calls
- **`response_validator`** - Validate tool calls before execution
- **`system_prompt`** - Compile prompts with tool definitions
- **`config_manager`** - Typed configuration management with validation
- **`logging_manager`** - Typed logging system with separate log files per key
- **`common_types`** - Shared data types across libraries

## Installation

### Prerequisites
- Python 3.7+
- Terminal with color support
- Unix-like environment (Linux, macOS, WSL)

### Setup

```bash
# Clone the repository
git clone <repository-url>
cd cli

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure LLM server (edit config.json)
# Set your server host, port, and model settings
```

### Start LLM Server

Using llama.cpp:
```bash
./server -m model.gguf --port 8080
```

Or configure `config.json` for your LLM server:
```json
{
  "llm_server": {
    "host": "localhost",
    "port": 8080,
    "endpoint": "/v1/chat/completions"
  }
}
```

## Usage

### Simple Chat
```bash
python3 bin/simple_llm_chat.py
```
Basic terminal chat without UI dependencies.

### Full UI Chat
```bash
python3 bin/llm_chat_app.py
```
Complete chat application with scrollable history and status indicators.

### Full CLI (Advanced)
```bash
./bin/full_cli
# or
python3 app/full_cli.py
```
Advanced CLI with comprehensive features:
- 192K context window with auto-compacting
- TODO list extraction and visualization
- Tool execution with minimal indicators
- Commands: `/clear`, `/help`, `/todos`, `/context`, `/exit`
- ESC key to interrupt streaming
- Real-time token streaming display
- Context usage monitoring

### Example Application
```bash
python3 bin/example_chat.py
```
Demonstrates the UI system with mock AI responses.

## Code Examples

### Using LLM Stream
```python
from libs.llm_stream import send, stream, LLMEndpoint

# Simple synchronous query
response = send("What is 2+2?")
print(response)

# Streaming with callback
def on_token(token: str, is_complete: bool):
    print(token, end="" if not is_complete else "\n")
    if is_complete:
        print("Done!")

stream("Tell me a story", on_token)
```

### Using Tools
```python
from libs.tools import ToolsManager

# Initialize with format
manager = ToolsManager(format_type='openai')

# List available tools
tools = manager.list_tools(tags=['developer'])

# Execute a tool
result = await manager.execute_tool('read_file', {
    'file_path': 'config.json'
})
```

### Using LLM Manager with Profiles
```python
from base import LLMManager, LLMMode

manager = LLMManager()

# Switch to coding mode with developer tools
manager.set_mode(LLMMode.CODING)

# Send message with appropriate profile
response = await manager.chat(
    "Write a Python function",
    execute_tools=True
)
```

### Creating Custom Tools
```python
from libs.tools import Tool, Parameter

class MyTool(Tool):
    def get_name(self) -> str:
        return "my_tool"

    def get_description(self) -> str:
        return "Description of what the tool does"

    async def execute(self, **kwargs) -> Any:
        # Tool implementation
        return {"result": "success"}

# Register in tools/definitions/my_tool.py
tool = MyTool()
```

### Using Logging Manager
```python
from libs.logging_manager import create_logger, info, error, LogLevel

# Create typed loggers - each key gets its own log file
create_logger("app", level=LogLevel.INFO)
create_logger("database", level=LogLevel.DEBUG)
create_logger("api")

# Log to specific files
info("app", "Application started")
info("database", "Connected to PostgreSQL", host="localhost", port=5432)
error("api", "Request failed", endpoint="/users", status_code=404)

# Files created:
# - logs/app.log
# - logs/database.log
# - logs/api.log
```

## Configuration

Edit `config.json` to customize:

- **`llm_server`** - LLM server connection settings
- **`app`** - Application settings (name, version, debug)
- **`ui`** - UI preferences (colors, limits)
- **`logging`** - Log levels and file locations
- **`messaging`** - Message filters and system prompts

### Prompt Modes

The CLI includes three specialized AI modes with customizable prompts:

- **Coder** 💻 - Write clean, efficient, modular code (temp: 0.3)
- **Code Reviewer** 🔍 - Review code for bugs, security, performance (temp: 0.2)
- **Architect** 🏗️ - Design systems, create plans, focus on modularity (temp: 0.4)

#### Seed Prompts

Each mode can be configured with seed prompts that initialize conversations:

```json
"modes": {
    "code_reviewer": {
        "seed_prompts": {
            "user": "Please review the following code:",
            "assistant": "I'll review your code for bugs and best practices."
        }
    }
}
```

Seed prompts are automatically added when:
- Starting the app with a mode that has seed prompts configured
- Switching to a new mode with an empty conversation

System prompts are stored in `prompts/`:
- `coder.md` - Development-focused prompt
- `code_reviewer.md` - Code review prompt
- `architect.md` - System design prompt

## Built-in Tools

The system includes 12+ built-in tools:

### File Operations
- `read_file` - Read file contents
- `write_file` - Write to files
- `replace` - Replace text in files
- `glob` - Find files with patterns
- `list_directory` - List directory contents

### Search & Analysis
- `search_file_content` - Search with regex
- `web_fetch` - Fetch and process web content

### System Operations
- `run_shell_command` - Execute shell commands
- `calculate` - Mathematical calculations
- `save_memory` - Persistent note storage
- `todo_write` - Task management

### Batch Operations
- `read_many_files` - Read multiple files at once

## Key Bindings

### Navigation
- `↑/↓` - Command history
- `←/→` - Cursor movement
- `PgUp/PgDn` - Scroll conversation
- `Home/End` - Line start/end

### Editing
- `Ctrl-A/E` - Line beginning/end
- `Ctrl-K` - Kill to end of line
- `Ctrl-U` - Clear line
- `Ctrl-W` - Delete word
- `Alt-B/F` - Move word backward/forward

### Special
- `Enter` - Send message
- `ESC` - Options menu
- `/` - Commands (when empty)
- `Ctrl-C` - Exit

## Testing

### Integration Tests

The `tests/` directory contains comprehensive integration tests:
```bash
# Run all integration tests
source venv/bin/activate
python3 tests/run_tests.py

# Run specific library tests
python3 tests/integration/test_llm_stream.py       # LLM streaming tests
python3 tests/integration/test_config_manager.py   # Config management tests
python3 tests/integration/test_response_validator.py # Response validation tests

# Run with different verbosity
python3 tests/run_tests.py -v  # Verbose
python3 tests/run_tests.py -q  # Quiet
```

### Example Test Scripts

Test scripts are in `tmp/`:
```bash
# Test LLM streaming
python3 tmp/test_simplified_llm.py

# Test streaming with tools integration
python3 tmp/test_streaming_tools.py

# Test tool system
python3 tmp/test_new_tools.py

# Test response parsing
python3 tmp/test_response_parser.py

# Test LLM manager
python3 tmp/test_llm_manager.py

# Test logging manager
python3 tmp/test_logging_manager.py
```

### Testing Streaming with Tools

The `test_streaming_tools.py` script demonstrates:
- Streaming LLM responses with real-time token display
- Automatic tool call detection and execution
- System prompt compilation with tool definitions
- Configuration loading from `config.json`
- Comprehensive logging with typed loggers
- Interactive chat mode with tool support

Run it with a configured LLM server:
```bash
# Ensure your LLM server is running
./server -m model.gguf --port 8080

# Run the test app
python3 tmp/test_streaming_tools.py
```

## Architecture

The application follows a modular architecture:

### Library Pattern
Each library module follows:
```
module/
├── api.py       # Public interface
├── __init__.py  # Exports
└── base/        # Internal implementation
```

### Key Design Principles
- **Clean APIs** - Simple, intuitive interfaces
- **Separation of Concerns** - Clear module boundaries
- **Extensibility** - Easy to add new tools, parsers, formatters
- **Type Safety** - Comprehensive type hints
- **Async Support** - Tools and operations support async

## Troubleshooting

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for detailed troubleshooting guide.

### Quick Fixes

#### Connection Issues
```bash
# Check server is running
curl http://localhost:8080/v1/models

# Check logs
tail -f logs/llm_client.log
```

#### UI Not Displaying
```bash
# Run diagnostic
source venv/bin/activate
python3 tmp/diagnose_ui.py

# Test with simple CLI instead
python3 app/simple_cli.py
```

#### Module Import Errors
- Ensure virtual environment is activated: `source venv/bin/activate`
- Install missing dependencies: `pip install -r requirements.txt`
- Check Python version: `python3 --version` (requires 3.7+)

## Development

### Adding New Libraries
1. Create in `libs/your_module/`
2. Follow the API pattern (see `libs/README.md`)
3. Add documentation

### Adding New Tools
1. Create in `libs/tools/definitions/`
2. Inherit from `Tool` base class
3. Implement required methods

### Adding New Prompts
1. Create markdown file in `prompts/`
2. Reference in LLMManager or config

## Dependencies

Core dependencies:
- `requests` - HTTP client
- `sseclient-py` - SSE streaming
- `aiohttp` - Async HTTP (optional)

No heavy external dependencies required.

## License

MIT

## Contributing

See [CLAUDE.md](CLAUDE.md) for development guidelines and conventions.

## Documentation

- [Library Documentation](libs/README.md) - Detailed library API documentation
- [Design Documentation](design/DESIGN.md) - System architecture and design
- [Development Guidelines](CLAUDE.md) - Development conventions