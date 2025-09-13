"""
System Prompt Package

Provides system prompt compilation with tool integration for different LLM formats.
"""

from .api import (
    SystemPromptManager,
    SystemPromptConfig,
    compile_prompt
)

__version__ = '1.0.0'

__all__ = [
    'SystemPromptManager',
    'SystemPromptConfig',
    'compile_prompt'
]