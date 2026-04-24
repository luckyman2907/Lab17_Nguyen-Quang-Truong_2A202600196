"""Short-term memory: Conversation buffer with sliding window"""
from typing import List, Dict
from datetime import datetime

class ShortTermMemory:
    """
    Short-term memory using sliding window approach.
    Keeps only the most recent N messages to maintain context.
    """
    
    def __init__(self, max_messages: int = 10):
        self.max_messages = max_messages
        self.messages: List[Dict] = []
    
    def add_message(self, role: str, content: str):
        """
        Add a message to short-term memory with timestamp.
        Automatically trims to max_messages using sliding window.
        
        Args:
            role: 'user' or 'assistant'
            content: Message content
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        self.messages.append(message)
        
        # Sliding window: keep only last N messages
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
    
    def get_messages(self, limit: int = None) -> List[Dict]:
        """
        Retrieve recent messages.
        
        Args:
            limit: Optional limit, defaults to all messages in buffer
            
        Returns:
            List of message dictionaries
        """
        if limit:
            return self.messages[-limit:]
        return self.messages.copy()
    
    def get_last_user_message(self) -> str:
        """Get the most recent user message"""
        for msg in reversed(self.messages):
            if msg['role'] == 'user':
                return msg['content']
        return ""
    
    def count_messages(self) -> int:
        """Count total messages in buffer"""
        return len(self.messages)
    
    def clear(self):
        """Clear all short-term memory"""
        self.messages = []
    
    def get_conversation_summary(self) -> str:
        """Get a text summary of recent conversation"""
        if not self.messages:
            return "No recent conversation"
        
        summary = []
        for msg in self.messages[-5:]:  # Last 5 messages
            summary.append(f"{msg['role']}: {msg['content'][:100]}")
        return "\n".join(summary)
