# Tools System Design Document

## Overview

The Tools System provides a comprehensive framework for integrating function calling capabilities with various Large Language Model (LLM) backends. It enables LLMs to execute actions through a standardized interface while supporting multiple communication formats.

## Architecture

### Component Hierarchy

```
ToolsManager
    ├── Tool Instances (Python modules)
    │   ├── Base Tool (abstract)
    │   └── Concrete Tool Implementations
    ├── Formatters
    │   ├── QwenFormatter (XML)
    │   ├── OpenAIFormatter (JSON)
    │   ├── AnthropicFormatter (JSON)
    │   └── LlamaFormatter (Text)
    └── Tool Registry (runtime loaded tools)
```

### Core Components

#### 1. Base Tool Class (`base_tool.py`)

**Purpose**: Abstract base class defining the tool interface.

**Key Responsibilities**:
- Define tool metadata (name, description, tags)
- Specify parameters with validation rules
- Provide async execution interface
- Support parameter validation
- Enable tag-based categorization

**Design Decisions**:
- **Async by default**: All tool execution is async to prevent blocking
- **Validation built-in**: Parameters are validated before execution
- **Tag-based filtering**: Tools can be grouped and filtered by tags
- **Self-documenting**: Tools provide their own metadata and examples

```python
class Tool(ABC):
    - get_name() -> str
    - get_description() -> str
    - get_parameters() -> List[Parameter]
    - get_tags() -> List[str]
    - async execute(**kwargs) -> Any
    - validate_params(params) -> (bool, error_msg)
```

#### 2. Tools Manager (`tools_manager.py`)

**Purpose**: Central management system for tool loading, execution, and formatting.

**Key Responsibilities**:
- Dynamic tool loading from Python modules
- Tool execution with validation
- Format conversion for different LLMs
- Tag-based tool filtering
- Tool call parsing from LLM responses

**Design Decisions**:
- **Plugin architecture**: Tools are loaded dynamically from `definitions/` directory
- **Format agnostic**: Supports multiple LLM formats through formatter abstraction
- **Runtime discovery**: Tools are discovered and loaded at runtime
- **Stateless execution**: Each tool execution is independent

```python
class ToolsManager:
    - load_tools() -> None
    - execute_tool(name, params) -> Any
    - format_tools(tool_names, format_type, tags) -> Any
    - parse_tool_call(response, format_type) -> Dict
    - list_tools(tags) -> List[str]
    - get_tools_by_tags(tags, match_all) -> Dict[str, Tool]
```

#### 3. Formatters (`formatters.py`)

**Purpose**: Convert tool definitions between different LLM formats.

**Supported Formats**:
1. **Qwen (XML)**: XML-based format for Qwen models
2. **OpenAI (JSON)**: Function calling format for GPT models
3. **Anthropic (JSON)**: Tool use format for Claude models
4. **Llama (Text)**: Text-based format for Llama models

**Design Decisions**:
- **Strategy pattern**: Each formatter implements a common interface
- **Bidirectional**: Format tools for LLM and parse tool calls from responses
- **Factory pattern**: FormatterFactory creates appropriate formatter instances
- **Extensible**: New formats can be added by implementing ToolFormatter interface

```python
class ToolFormatter(ABC):
    - format_tools(tools) -> formatted_output
    - parse_tool_call(response) -> tool_call_dict
```

#### 4. Parameter System

**Purpose**: Define and validate tool parameters.

**Features**:
- Type specifications (string, integer, boolean, array, object)
- Validation constraints (min/max, enum, required)
- Default values
- Nested structures support

**Design Decisions**:
- **Dataclass-based**: Parameters use dataclasses for clean definition
- **Rich constraints**: Support for minimum, maximum, enum, patterns
- **Type safety**: Parameters are validated against their type specifications

```python
@dataclass
class Parameter:
    name: str
    type: str
    description: str
    required: bool = False
    default: Any = None
    enum: Optional[List[str]] = None
    minimum: Optional[float] = None
    maximum: Optional[float] = None
```

## Tag System Design

### Purpose
Enable selective tool loading for different operational modes (safe mode, developer mode, research mode, etc.).

### Implementation
- All tools have a default `'base'` tag
- Tools can specify additional tags via `get_tags()`
- Manager supports filtering by single or multiple tags
- Supports both OR (any tag) and AND (all tags) logic

### Current Tag Categories
- **base**: All tools (default)
- **developer**: Development and debugging tools
- **system**: System interaction tools
- **web**: Web-related tools
- **research**: Information gathering tools
- **memory**: Storage and recall tools
- **debug**: Debugging and inspection tools

### Use Cases
1. **Safe Mode**: Only non-destructive tools
2. **Developer Mode**: Include system and debug tools
3. **Research Mode**: Web and memory tools
4. **Custom Modes**: Any combination of tags

## Tool Lifecycle

### 1. Tool Loading
```
Startup → Scan definitions/ → Import Python modules → 
Register tools → Validate tool interface → Ready
```

### 2. Tool Execution
```
LLM Response → Parse tool call → Validate parameters → 
Execute tool → Handle result → Return to LLM
```

### 3. Format Conversion
```
Select tools (by name/tag) → Convert to dict → 
Apply formatter → Return formatted output
```

## Data Flow

```
LLM Request with Tools
         ↓
Format tools for LLM type
         ↓
LLM processes with tools
         ↓
LLM generates tool call
         ↓
Parse tool call from response
         ↓
Validate parameters
         ↓
Execute tool asynchronously
         ↓
Return result to LLM
         ↓
LLM incorporates result
         ↓
Final response to user
```

## Error Handling Strategy

### Validation Errors
- Parameters are validated before execution
- Clear error messages returned
- No execution if validation fails

### Execution Errors
- Exceptions caught and returned as error results
- Tool continues to be available
- Errors logged for debugging

### Format Errors
- Invalid format types rejected with clear message
- Parsing errors handled gracefully
- Fallback to no tool call if parsing fails

## Security Considerations

### Current Implementation
- No permission system (all tools executable)
- Basic parameter validation
- File operations use absolute paths

### Future Enhancements
1. **Permission System**: Role-based tool access
2. **Sandboxing**: Isolated execution environment
3. **Rate Limiting**: Prevent tool abuse
4. **Audit Logging**: Track all tool executions
5. **Input Sanitization**: Enhanced parameter cleaning

## Performance Considerations

### Current Optimizations
- Tools loaded once at startup
- Async execution prevents blocking
- Lightweight parameter validation

### Bottlenecks
- No caching of tool results
- Full tool list formatted each time
- Sequential tool loading at startup

### Future Optimizations
1. **Result Caching**: Cache frequently used results
2. **Lazy Loading**: Load tools on demand
3. **Parallel Loading**: Load tools concurrently
4. **Format Caching**: Cache formatted tool definitions

## Extensibility

### Adding New Tools
1. Create Python file in `definitions/`
2. Inherit from `Tool` base class
3. Implement required methods
4. Tool auto-discovered on next load

### Adding New Formats
1. Create formatter class inheriting from `ToolFormatter`
2. Implement `format_tools()` and `parse_tool_call()`
3. Register in `FormatterFactory`

### Adding New Parameter Types
1. Extend Parameter dataclass
2. Add validation logic in base Tool
3. Update formatters to handle new type

## Testing Strategy

### Unit Tests
- Individual tool execution
- Parameter validation
- Format conversion
- Tag filtering

### Integration Tests
- End-to-end tool execution
- Multi-tool workflows
- Format round-trips
- Error scenarios

### Test Files
- `tmp/test_new_tools.py`: Core functionality
- `tmp/test_all_tools.py`: Tool verification
- `tmp/test_tool_tags.py`: Tag system
- `tmp/example_llm_tools_integration.py`: Integration demo

## Design Patterns Used

### 1. Abstract Factory
- `FormatterFactory` creates formatter instances
- Abstracts formatter creation from usage

### 2. Strategy Pattern
- Different formatters implement same interface
- Runtime selection of formatting strategy

### 3. Plugin Architecture
- Tools loaded dynamically from directory
- No hardcoded tool references

### 4. Template Method
- Base Tool class defines structure
- Concrete tools implement specific behavior

### 5. Singleton
- ToolsManager typically used as singleton
- Single point of tool management

## Dependencies

### Required
- Python 3.7+ (async/await support)
- aiohttp (for web_fetch tool)

### Optional
- requests (sync HTTP as fallback)
- Additional tool-specific dependencies

## Future Roadmap

### Phase 1: Enhanced Security
- [ ] Permission system for tools
- [ ] Sandboxed execution environment
- [ ] Input sanitization improvements

### Phase 2: Performance
- [ ] Result caching system
- [ ] Lazy tool loading
- [ ] Parallel tool execution

### Phase 3: Advanced Features
- [ ] Tool composition (tools calling tools)
- [ ] Conditional tool execution
- [ ] Tool versioning support
- [ ] Remote tool execution

### Phase 4: Monitoring
- [ ] Execution metrics
- [ ] Performance profiling
- [ ] Usage analytics
- [ ] Error tracking

## Configuration

Tools system configuration in `config.json`:
```json
{
  "tools": {
    "enabled": true,
    "definitions_dir": "tools/definitions",
    "default_format": "qwen",
    "enable_caching": false,
    "max_execution_time": 30
  }
}
```

## API Reference

### ToolsManager API
```python
# Initialize
manager = ToolsManager(format_type='qwen')

# List tools
tools = manager.list_tools(tags=['base'])

# Execute tool
result = await manager.execute_tool('tool_name', params)

# Format for LLM
formatted = manager.to_qwen_format(tags=['safe'])

# Parse response
tool_call = manager.parse_tool_call(llm_response)
```

### Tool Implementation API
```python
class MyTool(Tool):
    def get_name(self) -> str
    def get_description(self) -> str
    def get_parameters(self) -> List[Parameter]
    def get_tags(self) -> List[str]
    async def execute(self, **kwargs) -> Any
```

## Conclusion

The Tools System provides a robust, extensible framework for LLM function calling. Its plugin architecture, multi-format support, and tag-based filtering make it suitable for various use cases while maintaining clean separation of concerns and ease of extension.