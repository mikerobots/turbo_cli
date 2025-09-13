"""
System Formatters for different LLM formats
"""

from .base import SystemFormatter
from .qwen_formatter import QwenSystemFormatter
from .openai_formatter import OpenAISystemFormatter
from .anthropic_formatter import AnthropicSystemFormatter
from .llama_formatter import LlamaSystemFormatter


def get_formatter(format_type: str, tools_manager=None) -> SystemFormatter:
    """
    Factory function to get the appropriate formatter

    Args:
        format_type: Type of formatter ('qwen', 'openai', 'anthropic', 'llama')
        tools_manager: Instance of ToolsManager for tool formatting

    Returns:
        SystemFormatter instance

    Raises:
        ValueError: If format_type is not supported
    """
    formatters = {
        'qwen': QwenSystemFormatter,
        'openai': OpenAISystemFormatter,
        'anthropic': AnthropicSystemFormatter,
        'llama': LlamaSystemFormatter
    }

    formatter_class = formatters.get(format_type.lower())
    if not formatter_class:
        raise ValueError(f"Unsupported format type: {format_type}")

    return formatter_class(tools_manager)


__all__ = [
    'SystemFormatter',
    'QwenSystemFormatter',
    'OpenAISystemFormatter',
    'AnthropicSystemFormatter',
    'LlamaSystemFormatter',
    'get_formatter'
]