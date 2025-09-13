# Messaging System

A modular messaging system for managing and filtering conversations between users and LLMs.

## Architecture

```
messaging/
├── __init__.py                 # Package initialization
├── conversation_manager.py     # Core conversation management
├── message_filter.py          # Filter base class and manager
├── filters/                   # Directory for filter modules
│   ├── 01_length_filter.py   # Truncates long messages
│   ├── 02_role_filter.py     # Filters by message role
│   ├── 03_keyword_filter.py  # Include/exclude by keywords
│   ├── 04_token_limit_filter.py # Manages token limits
│   └── 05_sanitization_filter.py # Removes sensitive data
└── README.md
```

## Components

### ConversationManager

Manages the conversation history between user and LLM.

```python
from messaging import ConversationManager

# Initialize with optional system prompt
manager = ConversationManager(system_prompt="You are a helpful assistant")

# Add messages
manager.add_user_message("Hello!")
manager.add_assistant_message("Hi there! How can I help?")

# Insert message at specific position
manager.insert_message(1, "user", "Actually, let me rephrase...")

# Retrieve messages
message = manager.get_message(0)  # Get specific message
recent = manager.get_messages_after(2)  # Get messages after index 2
system = manager.get_system_message()  # Get system prompt
first_five = manager.get_first_n_messages(5)  # Get first 5 messages
all_msgs = manager.get_all_messages()  # Get all messages

# Clear conversation (preserves system prompt)
manager.clear_conversation()
```

### FilterManager

Dynamically loads and applies filters to message lists.

```python
from messaging import FilterManager

# Initialize filter manager
filter_manager = FilterManager()

# Or specify custom filters directory
filter_manager = FilterManager(filters_directory="/path/to/filters")

# Apply all loaded filters
filtered_messages = filter_manager.apply_filters(messages)

# List active filters
active_filters = filter_manager.list_filters()
# Returns: [{"name": "LengthFilter", "description": "..."}, ...]

# Reload filters from directory
filter_manager.reload_filters()
```

### MessageFilter Base Class

All filters inherit from this abstract base class.

```python
from messaging import MessageFilter
from typing import List, Dict, Any

class CustomFilter(MessageFilter):
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # Your filtering logic here
        return filtered_messages
    
    def get_name(self) -> str:
        return "CustomFilter"
    
    def get_description(self) -> str:
        return "Description of what this filter does"
```

## Filter System

### How Filters Work

1. **Naming Convention**: Filters must follow the pattern `XX_name_filter.py` where XX is a two-digit number (01-99)
2. **Loading Order**: Filters are loaded and applied in numerical order based on their prefix
3. **Chaining**: Each filter receives the output of the previous filter
4. **Dynamic Loading**: Simply drop a new filter file in the `filters/` directory and reload

### Built-in Filters

#### 01_length_filter.py
Truncates messages that exceed a maximum length.
- Default: 1000 characters
- Adds `truncated: true` flag to modified messages

#### 02_role_filter.py
Filters messages by role (user, assistant, system).
- Default: Allows all roles
- Can be configured to include only specific roles

#### 03_keyword_filter.py
Include or exclude messages based on keywords.
- Supports multiple keywords
- Case-insensitive matching
- Can include or exclude matching messages

#### 04_token_limit_filter.py
Keeps conversation within token limits for API calls.
- Default: 4000 tokens (approximated as 4 chars/token)
- Preserves system messages
- Keeps most recent messages that fit

#### 05_sanitization_filter.py
Removes or masks sensitive information.
- URLs removal
- Email addresses removal
- Phone numbers removal
- Profanity masking (optional)

## Creating Custom Filters

### Step 1: Create Filter File

Create a new file in `messaging/filters/` following the naming pattern:

```python
# messaging/filters/06_custom_filter.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from message_filter import MessageFilter
from typing import List, Dict, Any

class MyCustomFilter(MessageFilter):
    def __init__(self, parameter: str = "default"):
        self.parameter = parameter
    
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # Your filtering logic
        filtered = []
        for message in messages:
            # Process each message
            if self.should_include(message):
                filtered.append(message)
        return filtered
    
    def should_include(self, message: Dict[str, Any]) -> bool:
        # Your logic here
        return True
    
    def get_name(self) -> str:
        return "MyCustomFilter"
    
    def get_description(self) -> str:
        return f"Custom filter with parameter: {self.parameter}"
```

### Step 2: Reload Filters

```python
filter_manager.reload_filters()
```

## Complete Example

```python
from messaging import ConversationManager, FilterManager

# Setup conversation
conv = ConversationManager(system_prompt="You are a helpful coding assistant")
conv.add_user_message("How do I read a file in Python?")
conv.add_assistant_message("You can use the open() function with a context manager...")
conv.add_user_message("Can you show me an example?")
conv.add_assistant_message("Here's an example:\n\n```python\nwith open('file.txt', 'r') as f:\n    content = f.read()\n```")

# Setup filtering
filter_manager = FilterManager()

# Get filtered messages for API call
messages = conv.get_all_messages()
filtered = filter_manager.apply_filters(messages)

print(f"Original: {len(messages)} messages")
print(f"Filtered: {len(filtered)} messages")

# Check what filters are active
for filter_info in filter_manager.list_filters():
    print(f"- {filter_info['name']}: {filter_info['description']}")
```

## Message Format

Messages follow this structure:

```python
{
    "role": "user" | "assistant" | "system",
    "content": "The message content",
    "truncated": true,  # Optional: Added by length filter
    # Additional metadata can be added by filters
}
```

## Best Practices

1. **Filter Order Matters**: Number your filters carefully as they execute in sequence
2. **Preserve System Messages**: Most filters should preserve system messages
3. **Non-Destructive**: Filters should return new message objects, not modify originals
4. **Metadata**: Add metadata fields (like `truncated`) to track filter actions
5. **Performance**: Keep filters efficient as they run on every message list
6. **Testing**: Test filters with edge cases (empty lists, malformed messages)

## Advanced Usage

### Programmatic Filter Management

```python
from messaging import FilterManager, MessageFilter

class RuntimeFilter(MessageFilter):
    def filter(self, messages):
        return messages[-10:]  # Keep last 10 messages
    
    def get_name(self):
        return "RuntimeFilter"
    
    def get_description(self):
        return "Keeps only last 10 messages"

# Add filter at runtime
filter_manager = FilterManager()
filter_manager.add_filter(RuntimeFilter())

# Remove specific filter
filter_manager.remove_filter("RuntimeFilter")

# Clear all filters
filter_manager.clear_filters()
```

### Custom Filter Directory

```python
# Use filters from multiple directories
primary_filters = FilterManager("./messaging/filters")
custom_filters = FilterManager("./custom_filters")

messages = primary_filters.apply_filters(messages)
messages = custom_filters.apply_filters(messages)
```

## Integration with AI Chat Application

```python
from messaging import ConversationManager, FilterManager

class AIChatApp:
    def __init__(self):
        self.conversation = ConversationManager()
        self.filter_manager = FilterManager()
    
    def prepare_api_messages(self):
        # Get all messages
        messages = self.conversation.get_all_messages()
        
        # Apply filters for API constraints
        filtered = self.filter_manager.apply_filters(messages)
        
        return filtered
    
    def send_to_api(self, user_input):
        # Add user message
        self.conversation.add_user_message(user_input)
        
        # Prepare filtered messages for API
        api_messages = self.prepare_api_messages()
        
        # Send to API (pseudo-code)
        response = api.chat(api_messages)
        
        # Add response to conversation
        self.conversation.add_assistant_message(response)
```