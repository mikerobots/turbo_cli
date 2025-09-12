from typing import List, Dict, Any
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from message_filter import MessageFilter


class TokenLimitFilter(MessageFilter):
    def __init__(self, max_tokens: int = 4000, chars_per_token: float = 4.0):
        self.max_tokens = max_tokens
        self.chars_per_token = chars_per_token
        self.max_chars = int(max_tokens * chars_per_token)
    
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not messages:
            return messages
        
        system_messages = [m for m in messages if m.get("role") == "system"]
        non_system_messages = [m for m in messages if m.get("role") != "system"]
        
        total_chars = sum(len(m.get("content", "")) for m in system_messages)
        
        filtered = system_messages.copy()
        
        for message in reversed(non_system_messages):
            message_chars = len(message.get("content", ""))
            if total_chars + message_chars <= self.max_chars:
                filtered.insert(len(system_messages), message)
                total_chars += message_chars
            else:
                break
        
        return filtered
    
    def get_name(self) -> str:
        return "TokenLimitFilter"
    
    def get_description(self) -> str:
        return f"Keeps most recent messages within {self.max_tokens} token limit"