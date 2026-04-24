"""Episodic memory: Past events and completed tasks"""
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

class EpisodicMemory:
    """
    Episodic memory for storing past events, tasks, and outcomes.
    Each episode has: timestamp, event_type, description, outcome, context.
    Backend: JSON file (can be upgraded to log store/database)
    """
    
    def __init__(self, storage_path: str = "data/episodes.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.episodes = self._load()
    
    def _load(self) -> List[Dict]:
        """Load episodes from storage"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print(f"Warning: Could not parse {self.storage_path}, starting fresh")
                return []
        return []
    
    def _save(self):
        """Save episodes to storage"""
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.episodes, f, ensure_ascii=False, indent=2)
    
    def add_episode(self, 
                   event_type: str, 
                   description: str, 
                   outcome: str = None,
                   context: Dict = None):
        """
        Add a new episode to memory.
        
        Args:
            event_type: Type of event (e.g., 'task_completed', 'error_fixed', 'learning')
            description: Detailed description of what happened
            outcome: Result or outcome of the event
            context: Additional context (tags, related entities, etc.)
        """
        episode = {
            "id": len(self.episodes) + 1,
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "description": description,
            "outcome": outcome,
            "context": context or {}
        }
        self.episodes.append(episode)
        self._save()
        print(f"[Episodic] Added episode #{episode['id']}: {event_type}")
    
    def get_recent_episodes(self, limit: int = 5) -> List[Dict]:
        """
        Retrieve most recent episodes.
        
        Args:
            limit: Number of recent episodes to retrieve
            
        Returns:
            List of episode dictionaries
        """
        return self.episodes[-limit:] if self.episodes else []
    
    def get_all_episodes(self) -> List[Dict]:
        """Retrieve all episodes"""
        return self.episodes.copy()
    
    def search_episodes(self, keyword: str) -> List[Dict]:
        """
        Search episodes by keyword in description or outcome.
        
        Args:
            keyword: Search term
            
        Returns:
            List of matching episodes
        """
        keyword_lower = keyword.lower()
        results = []
        
        for ep in self.episodes:
            description = ep.get('description', '').lower()
            outcome = ep.get('outcome', '').lower()
            event_type = ep.get('event_type', '').lower()
            
            if (keyword_lower in description or 
                keyword_lower in outcome or 
                keyword_lower in event_type):
                results.append(ep)
        
        return results
    
    def get_episodes_by_type(self, event_type: str) -> List[Dict]:
        """
        Get all episodes of a specific type.
        
        Args:
            event_type: Event type to filter by
            
        Returns:
            List of matching episodes
        """
        return [ep for ep in self.episodes 
                if ep.get('event_type') == event_type]
    
    def get_episode_by_id(self, episode_id: int) -> Optional[Dict]:
        """Get a specific episode by ID"""
        for ep in self.episodes:
            if ep.get('id') == episode_id:
                return ep
        return None
    
    def delete_episode(self, episode_id: int) -> bool:
        """
        Delete a specific episode by ID.
        
        Args:
            episode_id: Episode ID to delete
            
        Returns:
            True if deleted, False if not found
        """
        for i, ep in enumerate(self.episodes):
            if ep.get('id') == episode_id:
                del self.episodes[i]
                self._save()
                print(f"[Episodic] Deleted episode #{episode_id}")
                return True
        return False
    
    def clear_all(self):
        """Clear all episodes"""
        self.episodes = []
        self._save()
        print("[Episodic] All episodes cleared")
    
    def get_episodes_summary(self, limit: int = 5) -> str:
        """
        Get a human-readable summary of recent episodes.
        
        Args:
            limit: Number of recent episodes to include
            
        Returns:
            Formatted string summary
        """
        if not self.episodes:
            return "No episodes recorded"
        
        recent = self.get_recent_episodes(limit)
        summary = []
        
        for ep in recent:
            timestamp = ep.get('timestamp', '')[:10]  # Date only
            event_type = ep.get('event_type', 'unknown')
            description = ep.get('description', '')[:80]  # Truncate
            outcome = ep.get('outcome', 'N/A')
            
            summary.append(f"[{timestamp}] {event_type}: {description}")
            if outcome and outcome != 'N/A':
                summary.append(f"  → Outcome: {outcome}")
        
        return "\n".join(summary)
    
    def count_episodes(self) -> int:
        """Count total episodes"""
        return len(self.episodes)
    
    def get_statistics(self) -> Dict:
        """Get statistics about episodes"""
        if not self.episodes:
            return {"total": 0, "by_type": {}}
        
        stats = {
            "total": len(self.episodes),
            "by_type": {}
        }
        
        for ep in self.episodes:
            event_type = ep.get('event_type', 'unknown')
            stats["by_type"][event_type] = stats["by_type"].get(event_type, 0) + 1
        
        return stats
