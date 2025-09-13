from typing import List, Dict, Any, Set
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from message_filter import MessageFilter


class RoleFilter(MessageFilter):
    def __init__(self, allowed_roles: Set[str] = None):
        if allowed_roles is None:
            allowed_roles = {"user", "assistant", "system"}
        self.allowed_roles = allowed_roles
    
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            message for message in messages 
            if message.get("role") in self.allowed_roles
        ]
    
    def get_name(self) -> str:
        return "RoleFilter"
    
    def get_description(self) -> str:
        return f"Filters messages to only include roles: {', '.join(self.allowed_roles)}"