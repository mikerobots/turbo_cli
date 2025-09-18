"""
System Prompt Package

Provides system prompt compilation with tool integration for different LLM formats.
"""

from .api import (
    SystemPromptManager,
    SystemPromptConfig,
    ContextBuilder,
    StandardContext,
    create_context,
    compile_prompt,
    compile_with_context,
)

__version__ = '1.1.0'

__all__ = [
    'SystemPromptManager',
    'SystemPromptConfig',
    'ContextBuilder',
    'StandardContext',
    'create_context',
    'compile_prompt',
    'compile_with_context',
]