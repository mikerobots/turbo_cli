# Terminal AI Chat Application

A terminal-based AI chat system with llama.cpp integration, built-in tools, and customizable prompts.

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
python3 llm_chat_app.py     # Full UI chat
```

## Project Structure

```
cli/
├── config.json              # Configuration
├── system_prompt.md         # Default prompt
├── simple_llm_chat.py       # Simple terminal chat
├── llm_chat_app.py         # Full UI chat
├── base/                   # Core components (config, logger, LLM client)
├── messaging/              # Message management and filters
├── tools/                  # Tool system (12 built-in tools)
├── ui/                     # Terminal UI components
├── prompts/                # System prompts for different modes
├── tmp/                    # Test scripts
└── logs/                   # Application logs
```


## Key Features

### 🤖 LLM Integration
- **Multiple Formats**: Supports Qwen, OpenAI, Anthropic, and Llama formats
- **Streaming**: Real-time SSE streaming for responses
- **Prompt Profiles**: Pre-configured modes (Chat, Coding, Research, Creative, Technical)
- **Custom Profiles**: Create and save your own profiles

### 🛠️ Built-in Tools (12 tools)
- File operations: read, write, search, replace
- Web fetching and searching
- Shell command execution
- Task management (todos)
- Mathematical calculations
- Memory/note saving

### 💬 Terminal UI
- Full Unix key bindings (Ctrl-A/E/K/U/W, Alt-B/F)
- Multi-line input with auto-expansion
- Command history navigation
- Scrollable conversation view
- Color-coded messages
- Interactive menus and dialogs

## Configuration

Edit `config.json` to customize:
- **llm_server**: Server connection settings (host, port, model)
- **prompts**: System prompt files and profiles
- **tools**: Tool selection and filtering
- **ui**: Colors, input limits, key bindings
- **logging**: Log levels and file locations

## Installation

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure server in config.json
# Edit llm_server section with your server details

# 4. Start llama.cpp server (separate terminal)
./server -m model.gguf --port 8080

# 5. Run the chat
python3 simple_llm_chat.py  # Simple version
python3 llm_chat_app.py     # Full UI version
```

## Usage Examples

### Basic LLM Chat
```python
from base import LLMClient

client = LLMClient()
messages = [{"role": "user", "content": "Hello!"}]
response = client.chat(messages)
print(response)
```

### Using Prompt Profiles
```python
from base import LLMManager, LLMMode

manager = LLMManager()
manager.set_mode(LLMMode.CODING)  # Coding mode with tools
response = await manager.chat(
    "Write a Python function",
    execute_tools=True
)
```

### Using Tools
```python
from tools import ToolsManager

manager = ToolsManager(format_type='openai')
result = await manager.execute_tool('read_file', {
    'file_path': 'example.txt'
})
```


## Creating Custom Tools

Add a new Python file in `tools/definitions/`:

```python
from tools.base_tool import Tool, Parameter

class MyTool(Tool):
    def get_name(self) -> str:
        return "my_tool"

    def get_description(self) -> str:
        return "Tool description"

    async def execute(self, **kwargs) -> Any:
        # Tool logic here
        return {"result": "success"}

tool = MyTool()
```

## Key Bindings

- **Navigation**: `↑/↓` (history), `←/→` (cursor), `PgUp/PgDn` (scroll)
- **Unix Keys**: `Ctrl-A/E` (line start/end), `Ctrl-K/U` (kill line), `Ctrl-W` (delete word)
- **Word Movement**: `Alt-B` (back), `Alt-F` (forward)
- **Special**: `Enter` (send), `ESC` (menu), `/` (commands), `Ctrl-C` (exit)


## Requirements

- Python 3.7+
- Terminal with color support
- Unix-like environment (Linux, macOS, WSL)

Dependencies:
- `requests` - HTTP client
- `sseclient-py` - SSE streaming
- `aiohttp` - Async HTTP (optional)

## Troubleshooting

- **Connection issues**: Check server is running: `curl http://localhost:8080/v1/models`
- **UI problems**: Use `simple_llm_chat.py` if terminal doesn't support curses
- **Check logs**: `tail -f logs/llm_client.log`

## Documentation

For detailed documentation on specific components:
- Tools system: See `tools/README.md`
- UI components: See `ui/README.md`
- Message filters: See `messaging/README.md`

## License

MIT