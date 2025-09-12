# System Prompts Configuration

The LLM client supports configurable system prompts loaded from markdown files, allowing you to customize the AI's behavior and expertise for different use cases.

## Configuration

### Setting the System Prompt File

In `config.json`, specify the system prompt file:

```json
"llm_server": {
    ...
    "system_prompt_file": "system_prompt.md"
}
```

### Default System Prompt

The default `system_prompt.md` provides a general-purpose helpful assistant configuration.

### Alternative System Prompts

You can create different system prompts for various use cases:

- `system_prompt.md` - General purpose assistant (default)
- `system_prompt_coding.md` - Specialized coding assistant
- Custom prompts for your specific needs

## Using Different System Prompts

### Method 1: Update config.json

Change the `system_prompt_file` in config.json:

```json
"system_prompt_file": "system_prompt_coding.md"
```

### Method 2: Programmatic Usage

```python
from base.llm_client import LLMClient, LLMConfig

# Use a specific system prompt file
config = LLMConfig(
    host="localhost",
    port=8080,
    system_prompt_file="system_prompt_coding.md"
)
client = LLMClient(config)

# The system prompt is automatically loaded and used
messages = client.create_messages("How do I optimize this Python code?")
response = client.chat(messages)
```

### Method 3: Runtime Override

```python
# Load default client
client = LLMClient()

# Override with custom system prompt
custom_prompt = "You are a specialized assistant for medical research..."
messages = client.create_messages(
    "What are the latest treatments?",
    system_prompt=custom_prompt  # Override the loaded prompt
)
```

## Creating Custom System Prompts

### Structure

A good system prompt should include:

1. **Role Definition**: Who/what the assistant is
2. **Core Expertise**: Areas of knowledge
3. **Response Guidelines**: How to structure responses
4. **Behavioral Rules**: Do's and don'ts
5. **Communication Style**: Tone and approach

### Example Template

```markdown
# [Assistant Type] System Prompt

You are a [role description].

## Core Expertise
- [Area 1]
- [Area 2]
- [Area 3]

## Response Guidelines
1. [Guideline 1]
2. [Guideline 2]
3. [Guideline 3]

## Behavioral Rules
- Always [behavior]
- Never [behavior]
- When [condition], then [action]

## Communication Style
- [Style attribute 1]
- [Style attribute 2]
```

## Testing System Prompts

### Quick Test

```bash
# Test current system prompt
python3 test_system_prompt.py

# Interactive test with current prompt
python3 simple_llm_chat.py
```

### Verify Loading

Check `logs/llm_client.log` for confirmation:
```
2025-09-11 23:27:45 - base.llm_client - INFO - Loaded system prompt from system_prompt.md
```

## Best Practices

1. **Keep prompts focused**: Specific prompts perform better than overly broad ones
2. **Test thoroughly**: Verify the assistant behaves as expected
3. **Version control**: Track changes to system prompts in git
4. **Document purpose**: Add comments explaining the prompt's use case
5. **Iterate based on results**: Refine prompts based on actual usage

## Switching Prompts Dynamically

For applications that need different prompts for different contexts:

```python
from base.llm_client import LLMClient, LLMConfig
from pathlib import Path

class MultiPromptClient:
    def __init__(self):
        self.clients = {}
        
    def get_client(self, prompt_type: str):
        if prompt_type not in self.clients:
            prompt_file = f"system_prompt_{prompt_type}.md"
            if Path(prompt_file).exists():
                config = LLMConfig(system_prompt_file=prompt_file)
                self.clients[prompt_type] = LLMClient(config)
            else:
                self.clients[prompt_type] = LLMClient()  # Use default
        
        return self.clients[prompt_type]

# Usage
multi_client = MultiPromptClient()

# Use coding assistant for code questions
coding_client = multi_client.get_client("coding")
response1 = coding_client.chat(messages_about_code)

# Use general assistant for other questions  
general_client = multi_client.get_client("general")
response2 = general_client.chat(messages_general)
```

## Monitoring and Logging

All system prompt operations are logged:

- **Loading**: When a prompt file is loaded
- **Errors**: If a prompt file cannot be read
- **Warnings**: If a specified file doesn't exist

Monitor `logs/llm_client.log` for system prompt related events.