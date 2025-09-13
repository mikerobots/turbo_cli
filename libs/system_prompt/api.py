"""
System Prompt API - Core interface for system prompt compilation

Simple, clean API for compiling system prompts with tool integration.
"""

from pathlib import Path
from typing import Optional, List, Any, Union

from .base.prompt_manager import SystemPromptManager, SystemPromptConfig


# Re-export core classes
__all__ = [
    'SystemPromptManager',
    'SystemPromptConfig',
    'compile_prompt'
]


def compile_prompt(
    system_prompt: Optional[str] = None,
    system_prompt_file: Optional[str] = None,
    tool_tags: Optional[List[str]] = None,
    include_tools: bool = True,
    tool_format: str = 'qwen',
    additional_context: Optional[str] = None,
    prompts_dir: Optional[Union[str, Path]] = None,
    tools_manager: Optional[Any] = None
) -> str:
    """
    Compile a system prompt with optional tool integration

    Args:
        system_prompt: Direct system prompt text
        system_prompt_file: Path to system prompt file
        tool_tags: List of tags to filter tools (default: ['base'])
        include_tools: Whether to include tools in the prompt
        tool_format: Format for tools ('qwen', 'openai', 'anthropic', 'llama')
        additional_context: Additional context to append
        prompts_dir: Directory containing prompt files
        tools_manager: Instance of ToolsManager

    Returns:
        Compiled system prompt string

    Examples:
        >>> # Simple prompt without tools
        >>> prompt = compile_prompt(system_prompt="You are a helper")

        >>> # From file with tools
        >>> prompt = compile_prompt(
        ...     system_prompt_file="coding.md",
        ...     tool_tags=['developer'],
        ...     tool_format='openai',
        ...     tools_manager=my_tools_manager
        ... )
    """
    manager = SystemPromptManager(prompts_dir, tools_manager)

    config = SystemPromptConfig(
        system_prompt=system_prompt,
        system_prompt_file=system_prompt_file,
        tool_tags=tool_tags or ['base'],
        include_tools=include_tools,
        tool_format=tool_format,
        additional_context=additional_context
    )

    return manager.compile_prompt(config)