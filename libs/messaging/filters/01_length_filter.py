from typing import List, Dict, Any
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from message_filter import MessageFilter


class LengthFilter(MessageFilter):
    def __init__(self, max_length: int = 1000):
        self.max_length = max_length
    
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        filtered = []
        for message in messages:
            if len(message.get("content", "")) <= self.max_length:
                filtered.append(message)
            else:
                truncated_message = message.copy()
                truncated_message["content"] = message["content"][:self.max_length] + "..."
                truncated_message["truncated"] = True
                filtered.append(truncated_message)
        return filtered
    
    def get_name(self) -> str:
        return "LengthFilter"
    
    def get_description(self) -> str:
        return f"Truncates messages longer than {self.max_length} characters"