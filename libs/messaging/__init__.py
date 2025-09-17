"""
Messaging System

Provides conversation management and message filtering capabilities.
"""

from .api import (
    # Classes
    ConversationManager,
    MessageFilter,
    FilterManager,
    ChatMLFormatter,

    # Factory functions
    create_conversation,
    create_filter_manager,

    # Utility functions
    apply_filters,
    format_messages_for_llm,
    format_messages_as_chatml,
    create_message,
    validate_message,
    get_message_stats
)

__all__ = [
    # Classes
    'ConversationManager',
    'MessageFilter',
    'FilterManager',
    'ChatMLFormatter',

    # Factory functions
    'create_conversation',
    'create_filter_manager',

    # Utility functions
    'apply_filters',
    'format_messages_for_llm',
    'format_messages_as_chatml',
    'create_message',
    'validate_message',
    'get_message_stats'
]