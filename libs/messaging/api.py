"""
Messaging System API

Public interface for the messaging system providing conversation management
and message filtering capabilities.
"""

from typing import List, Dict, Any, Optional, Union
from .base.conversation_manager import ConversationManager as _ConversationManager
from .base.message_filter import MessageFilter as _MessageFilter, FilterManager as _FilterManager
from .formatters.chatml_formatter import ChatMLFormatter


# Re-export main classes
ConversationManager = _ConversationManager
MessageFilter = _MessageFilter
FilterManager = _FilterManager


def create_conversation(system_prompt: Optional[str] = None) -> ConversationManager:
    """
    Create a new conversation manager instance

    Args:
        system_prompt: Optional system prompt to initialize conversation

    Returns:
        ConversationManager instance

    Example:
        >>> conversation = create_conversation("You are a helpful assistant")
        >>> conversation.add_user_message("Hello!")
        >>> conversation.add_assistant_message("Hi there!")
    """
    return ConversationManager(system_prompt)


def create_filter_manager(filters_dir: Optional[str] = None) -> FilterManager:
    """
    Create a new filter manager with optional filters directory

    Args:
        filters_dir: Directory containing filter modules (default: messaging/filters)

    Returns:
        FilterManager instance with loaded filters

    Example:
        >>> filters = create_filter_manager()
        >>> filtered_messages = filters.apply_filters(messages)
    """
    if filters_dir:
        return FilterManager(filters_dir)
    return FilterManager()


def apply_filters(messages: List[Dict[str, Any]],
                 filter_manager: Optional[FilterManager] = None) -> List[Dict[str, Any]]:
    """
    Apply filters to a list of messages

    Args:
        messages: List of message dictionaries
        filter_manager: Optional FilterManager instance (creates default if not provided)

    Returns:
        Filtered list of messages

    Example:
        >>> messages = [
        ...     {"role": "user", "content": "Hello"},
        ...     {"role": "assistant", "content": "Hi!"}
        ... ]
        >>> filtered = apply_filters(messages)
    """
    if filter_manager is None:
        filter_manager = FilterManager()
    return filter_manager.apply_filters(messages)


def format_messages_for_llm(conversation: ConversationManager,
                           include_system: bool = True,
                           max_messages: Optional[int] = None) -> List[Dict[str, str]]:
    """
    Format conversation messages for LLM consumption

    Args:
        conversation: ConversationManager instance
        include_system: Whether to include system message
        max_messages: Maximum number of messages to include (None for all)

    Returns:
        List of formatted message dictionaries

    Example:
        >>> conversation = create_conversation()
        >>> conversation.add_user_message("What's 2+2?")
        >>> messages = format_messages_for_llm(conversation)
        >>> # Send messages to LLM...
    """
    messages = []

    # Add system message if requested
    if include_system:
        system_msg = conversation.get_system_message()
        if system_msg:
            messages.append(system_msg)

    # Get conversation messages
    conv_messages = conversation.get_messages()

    # Limit messages if requested
    if max_messages and len(conv_messages) > max_messages:
        conv_messages = conv_messages[-max_messages:]

    messages.extend(conv_messages)
    return messages


def format_messages_as_chatml(messages: List[Dict[str, Any]]) -> str:
    """
    Format messages as ChatML string for Qwen models

    Args:
        messages: List of message dictionaries with 'role' and 'content'

    Returns:
        Formatted ChatML string ready to send to LLM

    Example:
        >>> messages = [
        ...     {"role": "system", "content": "You are helpful."},
        ...     {"role": "user", "content": "Hello"}
        ... ]
        >>> prompt = format_messages_as_chatml(messages)
        >>> # Send prompt string to LLM...
    """
    return ChatMLFormatter.format_messages(messages)


def create_message(role: str, content: str, **metadata) -> Dict[str, Any]:
    """
    Create a properly formatted message dictionary

    Args:
        role: Message role ('user', 'assistant', 'system')
        content: Message content
        **metadata: Additional metadata fields

    Returns:
        Message dictionary

    Example:
        >>> msg = create_message("user", "Hello!", timestamp=1234567890)
        >>> print(msg)  # {'role': 'user', 'content': 'Hello!', 'timestamp': 1234567890}
    """
    message = {
        'role': role,
        'content': content
    }
    message.update(metadata)
    return message


def validate_message(message: Dict[str, Any]) -> bool:
    """
    Validate that a message has required fields

    Args:
        message: Message dictionary to validate

    Returns:
        True if valid, False otherwise

    Example:
        >>> msg = {'role': 'user', 'content': 'Hello'}
        >>> validate_message(msg)  # True
        >>> validate_message({'content': 'Missing role'})  # False
    """
    return (
        isinstance(message, dict) and
        'role' in message and
        'content' in message and
        message['role'] in ['user', 'assistant', 'system']
    )


def get_message_stats(conversation: ConversationManager) -> Dict[str, Any]:
    """
    Get statistics about a conversation

    Args:
        conversation: ConversationManager instance

    Returns:
        Dictionary with conversation statistics

    Example:
        >>> stats = get_message_stats(conversation)
        >>> print(f"Total messages: {stats['total_messages']}")
        >>> print(f"User messages: {stats['user_messages']}")
    """
    messages = conversation.get_messages()

    return {
        'total_messages': len(messages),
        'user_messages': sum(1 for m in messages if m.get('role') == 'user'),
        'assistant_messages': sum(1 for m in messages if m.get('role') == 'assistant'),
        'has_system_prompt': conversation.get_system_message() is not None,
        'average_message_length': sum(len(m.get('content', '')) for m in messages) / len(messages) if messages else 0
    }


# Public exports
__all__ = [
    # Classes
    'ConversationManager',
    'MessageFilter',
    'FilterManager',

    # Factory functions
    'create_conversation',
    'create_filter_manager',

    # Utility functions
    'apply_filters',
    'format_messages_for_llm',
    'create_message',
    'validate_message',
    'get_message_stats'
]