"""
ChatML Formatter for Qwen and other models using ChatML format

Formats messages into the ChatML format:
<|im_start|>role
content<|im_end|>
"""

from typing import List, Dict, Any


class ChatMLFormatter:
    """Formats messages into ChatML format for Qwen models."""

    @staticmethod
    def format_messages(messages: List[Dict[str, Any]]) -> str:
        """
        Format messages into ChatML format string.

        Args:
            messages: List of message dictionaries with 'role' and 'content'

        Returns:
            Formatted ChatML string ready to send to LLM

        Example:
            >>> messages = [
            ...     {"role": "system", "content": "You are helpful."},
            ...     {"role": "user", "content": "Hello"}
            ... ]
            >>> formatted = ChatMLFormatter.format_messages(messages)
            >>> print(formatted)
            <|im_start|>system
            You are helpful.<|im_end|>
            <|im_start|>user
            Hello<|im_end|>
            <|im_start|>assistant
        """
        formatted_parts = []

        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')

            # Format as ChatML
            formatted_parts.append(f"<|im_start|>{role}\n{content}<|im_end|>")

        # Add the assistant prompt at the end for the model to continue
        formatted_parts.append("<|im_start|>assistant\n")

        # Join all parts with newlines
        return "\n".join(formatted_parts)

    @staticmethod
    def format_single_message(role: str, content: str) -> str:
        """
        Format a single message in ChatML format.

        Args:
            role: Message role (system, user, assistant)
            content: Message content

        Returns:
            Formatted ChatML message
        """
        return f"<|im_start|>{role}\n{content}<|im_end|>"

    @staticmethod
    def extract_assistant_response(response: str) -> str:
        """
        Extract the assistant's response from ChatML formatted output.

        Args:
            response: Raw response that may contain ChatML tags

        Returns:
            Clean assistant response without tags
        """
        # Remove any trailing <|im_end|> if present
        if response.endswith("<|im_end|>"):
            response = response[:-len("<|im_end|>")]

        # Remove any leading assistant tag if present
        if response.startswith("<|im_start|>assistant\n"):
            response = response[len("<|im_start|>assistant\n"):]
        elif response.startswith("<|im_start|>assistant"):
            response = response[len("<|im_start|>assistant"):]

        return response.strip()