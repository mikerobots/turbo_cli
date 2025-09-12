from typing import List, Dict, Any, Set
import sys
import os
import re
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from message_filter import MessageFilter


class KeywordFilter(MessageFilter):
    def __init__(self, keywords: Set[str] = None, exclude: bool = False):
        self.keywords = keywords or set()
        self.exclude = exclude
        self.compiled_patterns = [
            re.compile(r'\b' + re.escape(keyword) + r'\b', re.IGNORECASE)
            for keyword in self.keywords
        ]
    
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not self.keywords:
            return messages
        
        filtered = []
        for message in messages:
            content = message.get("content", "")
            has_keyword = any(pattern.search(content) for pattern in self.compiled_patterns)
            
            if (has_keyword and not self.exclude) or (not has_keyword and self.exclude):
                filtered.append(message)
        
        return filtered
    
    def get_name(self) -> str:
        return "KeywordFilter"
    
    def get_description(self) -> str:
        action = "Excludes" if self.exclude else "Includes only"
        return f"{action} messages containing keywords: {', '.join(self.keywords)}"