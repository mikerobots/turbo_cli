from typing import List, Dict, Any
import sys
import os
import re
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from message_filter import MessageFilter


class SanitizationFilter(MessageFilter):
    def __init__(self, remove_urls: bool = False, remove_emails: bool = False, 
                 remove_phone_numbers: bool = False, mask_profanity: bool = False):
        self.remove_urls = remove_urls
        self.remove_emails = remove_emails
        self.remove_phone_numbers = remove_phone_numbers
        self.mask_profanity = mask_profanity
        
        self.url_pattern = re.compile(r'https?://[^\s]+|www\.[^\s]+')
        self.email_pattern = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        self.phone_pattern = re.compile(r'[\+]?[(]?[0-9]{1,3}[)]?[-\s\.]?[(]?[0-9]{1,4}[)]?[-\s\.]?[0-9]{1,4}[-\s\.]?[0-9]{1,9}')
    
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        filtered = []
        for message in messages:
            new_message = message.copy()
            content = new_message.get("content", "")
            
            if self.remove_urls:
                content = self.url_pattern.sub("[URL REMOVED]", content)
            
            if self.remove_emails:
                content = self.email_pattern.sub("[EMAIL REMOVED]", content)
            
            if self.remove_phone_numbers:
                content = self.phone_pattern.sub("[PHONE REMOVED]", content)
            
            new_message["content"] = content
            filtered.append(new_message)
        
        return filtered
    
    def get_name(self) -> str:
        return "SanitizationFilter"
    
    def get_description(self) -> str:
        features = []
        if self.remove_urls:
            features.append("URLs")
        if self.remove_emails:
            features.append("emails")
        if self.remove_phone_numbers:
            features.append("phone numbers")
        if self.mask_profanity:
            features.append("profanity")
        
        if features:
            return f"Removes/masks: {', '.join(features)}"
        return "No sanitization active"