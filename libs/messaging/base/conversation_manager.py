class ConversationManager:
    def __init__(self, system_prompt=None):
        self.messages = []
        if system_prompt:
            self.messages.append({"role": "system", "content": system_prompt})
    
    def add_user_message(self, content):
        self.messages.append({"role": "user", "content": content})
    
    def add_assistant_message(self, content):
        self.messages.append({"role": "assistant", "content": content})
    
    def insert_message(self, index, role, content):
        if role not in ["system", "user", "assistant"]:
            raise ValueError(f"Invalid role: {role}. Must be 'system', 'user', or 'assistant'")
        self.messages.insert(index, {"role": role, "content": content})
    
    def get_message(self, index):
        if 0 <= index < len(self.messages):
            return self.messages[index]
        raise IndexError(f"Index {index} out of range. Conversation has {len(self.messages)} messages")
    
    def get_messages_after(self, index):
        if index < 0 or index >= len(self.messages):
            raise IndexError(f"Index {index} out of range. Conversation has {len(self.messages)} messages")
        return self.messages[index + 1:].copy()
    
    def get_system_message(self):
        for msg in self.messages:
            if msg["role"] == "system":
                return msg
        return None
    
    def get_first_n_messages(self, n):
        return self.messages[:n].copy()
    
    def get_all_messages(self):
        return self.messages.copy()
    
    def clear_conversation(self):
        system_messages = [msg for msg in self.messages if msg["role"] == "system"]
        self.messages = system_messages