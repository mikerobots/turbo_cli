"""
Response parsers for different LLM formats
"""

from .qwen_parser import QwenParser

# Parser registry
PARSERS = {
    'qwen': QwenParser,
}


def get_parser(format_type: str):
    """
    Get a parser instance for the specified format

    Args:
        format_type: The format type ('qwen', 'openai', etc.)

    Returns:
        Parser instance

    Raises:
        ValueError: If format_type is not supported
    """
    parser_class = PARSERS.get(format_type.lower())
    if not parser_class:
        raise ValueError(f"Unsupported format type: {format_type}")
    return parser_class()


__all__ = ['QwenParser', 'get_parser', 'PARSERS']