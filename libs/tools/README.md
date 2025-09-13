# Tools System Documentation

## Overview

The Tools System provides a flexible framework for defining, managing, and executing tools that can be integrated with various LLM backends. It supports multiple LLM formats including Qwen (XML), OpenAI (JSON), Anthropic/Claude, and Llama (text).

## Architecture

### Core Components

1. **Tool Base Class** (`base_tool.py`)
   - Abstract base class for all tools
   - Handles parameter validation
   - Provides async execution interface
   - Converts tools to dictionary format

2. **Tool Formatters** (`formatters.py`)
   - Format converters for different LLM backends
   - Parse tool calls from LLM responses
   - Support for Qwen, OpenAI, Anthropic, and Llama formats

3. **Tools Manager** (`tools_manager.py`)
   - Dynamic loading of Python tool modules
   - Tool execution with parameter validation
   - Format conversion for different LLMs
   - Tool call parsing from responses

## Tool Tagging System

Tools support a tagging system that allows you to group tools and selectively load them for different modes or contexts.

### Default Tags

- All tools automatically have the `'base'` tag by default
- Tools can override `get_tags()` to add custom tags

### Current Tag Categories

- **base** - All tools (default)
- **developer** - Development and debugging tools (e.g., run_shell_command, debug_inspect)
- **system** - System interaction tools (e.g., run_shell_command)
- **web** - Web-related tools (e.g., web_fetch)
- **research** - Research and information gathering tools (e.g., web_fetch)
- **memory** - Memory and storage tools (e.g., save_memory)
- **debug** - Debugging tools (e.g., debug_inspect)

### Using Tags

```python
from tools import ToolsManager

manager = ToolsManager()

# Get tools by tag
base_tools = manager.list_tools(tags=['base'])  # All tools
dev_tools = manager.list_tools(tags=['developer'])  # Developer tools only
web_tools = manager.list_tools(tags=['web'])  # Web tools only

# Get tools with multiple tags (OR logic - any of the tags)
tools = manager.list_tools(tags=['developer', 'system'])

# Get tools with multiple tags (AND logic - all tags required)
tools = manager.get_tools_by_tags(['base', 'developer'], match_all=True)

# Format only specific tagged tools for LLM
qwen_dev_tools = manager.to_qwen_format(tags=['developer'])
openai_web_tools = manager.to_openai_format(tags=['web'])

# Get all unique tags in use
all_tags = manager.get_all_tags()
```

### Use Cases for Tags

1. **Safe Mode** - Only load non-destructive tools
```python
safe_tools = manager.list_tools(tags=['base'])
# Further filter out potentially dangerous tools
safe_tools = [t for t in safe_tools if t not in ['run_shell_command', 'replace']]
```

2. **Developer Mode** - Include debugging and system tools
```python
dev_tools = manager.to_qwen_format(tags=['developer', 'debug'])
```

3. **Research Mode** - Web and memory tools for information gathering
```python
research_tools = manager.to_openai_format(tags=['web', 'research', 'memory'])
```

4. **File Operations Mode** - Only file-related tools
```python
file_tools = manager.list_tools(tags=['base'])
file_tools = [t for t in file_tools if 'file' in t or 'read' in t or 'write' in t]
```

## Creating a New Tool

Tools are Python modules that inherit from the `Tool` base class. Here's the structure:

```python
from tools.base_tool import Tool, Parameter

class MyTool(Tool):
    def get_name(self) -> str:
        return "my_tool"
    
    def get_description(self) -> str:
        return "Description of what the tool does"
    
    def get_tags(self) -> List[str]:
        # Optional: Add custom tags (base is included by default)
        return ['base', 'custom_tag', 'another_tag']
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="param1",
                type="string",
                description="Description of parameter",
                required=True
            ),
            Parameter(
                name="param2",
                type="integer",
                description="Optional parameter",
                default=10,
                minimum=1,
                maximum=100
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the tool logic."""
        param1 = kwargs.get('param1')
        param2 = kwargs.get('param2', 10)
        
        # Tool implementation
        result = do_something(param1, param2)
        
        return {
            "success": True,
            "result": result
        }

# Export the tool instance
tool = MyTool()
```

## Using the Tools System

### Basic Usage

```python
from tools import ToolsManager

# Initialize manager
manager = ToolsManager(format_type='qwen')

# List available tools
tools = manager.list_tools()

# Execute a tool
result = await manager.execute_tool('calculate', {
    'expression': '2 + 2',
    'precision': 0
})

# Format tools for LLM
tools_formatted = manager.format_tools()

# Parse tool call from LLM response
tool_call = manager.parse_tool_call(llm_response)
```

### Integration with LLM

```python
# Get tools in specific format
qwen_tools = manager.to_qwen_format()      # XML format
openai_tools = manager.to_openai_format()  # JSON format
anthropic_tools = manager.to_anthropic_format()  # Claude format
llama_tools = manager.to_llama_format()    # Text format

# Parse and execute tool calls
response = get_llm_response()
tool_call = manager.parse_tool_call(response)

if tool_call:
    result = await manager.execute_tool(
        tool_call['function'],
        tool_call['parameters']
    )
```

## Supported Formats

### Qwen Format (XML)
```xml
<tool_call>
<function=calculate>
<parameter=expression>2 + 2</parameter>
<parameter=precision>0</parameter>
</function>
</tool_call>
```

### OpenAI Format (JSON)
```json
{
  "function_call": {
    "name": "calculate",
    "arguments": "{\"expression\": \"2 + 2\", \"precision\": 0}"
  }
}
```

### Llama Format (Text)
```
FUNCTION: calculate PARAMS: {"expression": "2 + 2", "precision": 0}
```

## Available Tools

### Built-in Tools

1. **calculate** - Perform mathematical calculations
2. **read_file** - Read file contents from filesystem
3. **write_file** - Write content to files
4. **run_shell_command** - Execute shell commands

### Adding Custom Tools

1. Create a Python file in `tools/definitions/`
2. Inherit from the `Tool` base class
3. Implement required methods
4. Export a `tool` instance

## Parameter Types

Supported parameter types:
- `string` - Text values
- `integer` - Whole numbers
- `number` - Floating point numbers
- `boolean` - True/false values
- `array` - Lists of values
- `object` - Nested objects

Parameter constraints:
- `required` - Whether parameter is required
- `default` - Default value if not provided
- `enum` - List of allowed values
- `minimum/maximum` - Numeric bounds
- `min_length` - Minimum string length
- `min_items` - Minimum array length

## Error Handling

The system provides comprehensive error handling:

```python
# Validation before execution
is_valid, error = manager.validate_tool_call('tool_name', params)
if not is_valid:
    print(f"Validation error: {error}")

# Execution errors are returned in the result
result = await manager.execute_tool('tool_name', params)
if 'error' in result:
    print(f"Execution error: {result['error']}")
```

## Testing

Run the test suite:
```bash
python3 tmp/test_new_tools.py
```

Run the integration example:
```bash
python3 tmp/example_llm_tools_integration.py
```

## Migration from JSON Tools

If you have existing JSON tool definitions, convert them to Python:

1. Create a new Python file with the same name
2. Convert JSON structure to Tool class implementation
3. Implement the `execute` method with actual logic
4. Remove the old JSON file

## Best Practices

1. **Async Execution**: Always use `async/await` for tool execution
2. **Parameter Validation**: Define clear parameter constraints
3. **Error Handling**: Return errors in a consistent format
4. **Documentation**: Provide clear descriptions for tools and parameters
5. **Testing**: Test tools independently before integration

## Example Integration

See `tmp/example_llm_tools_integration.py` for a complete example of integrating the tools system with an LLM chat application.