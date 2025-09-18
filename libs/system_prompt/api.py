"""
System Prompt API - Core interface for system prompt compilation

Simple, clean API for compiling system prompts with tool integration.
"""

from pathlib import Path
from typing import Optional, List, Any, Union, Dict

from .base.prompt_manager import SystemPromptManager, SystemPromptConfig
from .base.context_builder import ContextBuilder, StandardContext, create_context


# Re-export core classes
__all__ = [
    'SystemPromptManager',
    'SystemPromptConfig',
    'ContextBuilder',
    'StandardContext',
    'create_context',
    'compile_prompt',
    'compile_with_context',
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


def compile_with_context(
    system_prompt: Optional[str] = None,
    system_prompt_file: Optional[str] = None,
    context_preset: str = 'standard',
    context_kwargs: Optional[Dict[str, Any]] = None,
    tool_tags: Optional[List[str]] = None,
    include_tools: bool = True,
    tool_format: str = 'qwen',
    additional_context: Optional[str] = None,
    prompts_dir: Optional[Union[str, Path]] = None,
    tools_manager: Optional[Any] = None
) -> str:
    """
    Compile a system prompt with automatic context injection

    Args:
        system_prompt: Direct system prompt text
        system_prompt_file: Path to system prompt file
        context_preset: Context preset ('minimal', 'standard', 'detailed', 'coding')
        context_kwargs: Arguments for context creation (working_directory, session_id, etc.)
        tool_tags: List of tags to filter tools (default: ['base'])
        include_tools: Whether to include tools in the prompt
        tool_format: Format for tools ('qwen', 'openai', 'anthropic', 'llama')
        additional_context: Additional context to append
        prompts_dir: Directory containing prompt files
        tools_manager: Instance of ToolsManager

    Returns:
        Compiled system prompt string with context

    Examples:
        >>> # Standard context with tools
        >>> prompt = compile_with_context(
        ...     system_prompt="You are a coding assistant",
        ...     context_preset='standard',
        ...     context_kwargs={'working_directory': '/home/user/project'},
        ...     include_tools=True,
        ...     tools_manager=my_tools_manager
        ... )

        >>> # Coding context without tools
        >>> prompt = compile_with_context(
        ...     system_prompt_file="coding.md",
        ...     context_preset='coding',
        ...     context_kwargs={
        ...         'working_directory': '/home/user/app',
        ...         'project_info': {'name': 'MyApp', 'type': 'Python'}
        ...     },
        ...     include_tools=False
        ... )
    """
    # Create context
    context_kwargs = context_kwargs or {}
    context = create_context(context_preset, **context_kwargs)

    # Build combined additional context
    combined_context = context
    if additional_context:
        combined_context = f"{context}\n\n{additional_context}"

    # Compile with context prepended
    manager = SystemPromptManager(prompts_dir, tools_manager)

    # If system_prompt is provided, prepend context to it
    if system_prompt:
        system_prompt = f"{context}\n\n{system_prompt}"
        config = SystemPromptConfig(
            system_prompt=system_prompt,
            system_prompt_file=None,  # Don't use file if prompt is provided
            tool_tags=tool_tags or ['base'],
            include_tools=include_tools,
            tool_format=tool_format,
            additional_context=additional_context  # Keep original additional context
        )
    else:
        # Use file and add context as additional_context
        config = SystemPromptConfig(
            system_prompt=None,
            system_prompt_file=system_prompt_file,
            tool_tags=tool_tags or ['base'],
            include_tools=include_tools,
            tool_format=tool_format,
            additional_context=combined_context
        )

    return manager.compile_prompt(config)