"""
LLM Stream - Simple streaming LLM communication

Core functionality: send data, check status, receive responses with callbacks.
"""

from .api import (
    # Core client
    LLMClient,

    # Simple functions
    send,
    stream,
    test,

    # Types (from api.py)
    ConnectionStatus,
    LLMResponse,
    ResponseCallback,
    CompletionCallback,
    StatusCallback
)

# Import LLMEndpoint from libs.common_types
from libs.common_types.llm_types import LLMEndpoint

# For backward compatibility with existing code
from .base.llm_client import (
    LLMConfig,
    Message,
    LLMClient as LegacyLLMClient
)

# Convenience aliases for backward compatibility
def connect(host="localhost", port=8080, **kwargs):
    """Legacy connect function"""
    return LLMClient(LLMEndpoint(host=host, port=port, **kwargs))

def connect_with_config():
    """Legacy connect with config function"""
    return LegacyLLMClient()

__all__ = [
    # New simplified API
    'LLMClient',
    'send',
    'stream',
    'test',

    # Types
    'LLMEndpoint',
    'ConnectionStatus',
    'LLMResponse',
    'ResponseCallback',
    'CompletionCallback',
    'StatusCallback',

    # Legacy compatibility
    'LLMConfig',
    'Message',
    'connect',
    'connect_with_config'
]