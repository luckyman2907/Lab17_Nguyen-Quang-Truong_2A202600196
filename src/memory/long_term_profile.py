"""Long-term profile memory: User profile and preferences"""
import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

class LongTermProfileMemory:
    """
    Long-term profile memory for storing user facts and preferences.
    Supports conflict resolution: newer facts override older ones.
    Backend: JSON file (can be upgraded to Redis/KV store)
    """
    
    def __init__(self, storage_path: str = "data/profile.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.profile = self._load()
    
    def _load(self) -> Dict:
        """Load profile from storage"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print(f"Warning: Could not parse {self.storage_path}, starting fresh")
                return {}
        return {}
    
    def _save(self):
        """Save profile to storage with pretty formatting"""
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.profile, f, ensure_ascii=False, indent=2)
    
    def update_fact(self, key: str, value: Any, metadata: Dict = None):
        """
        Update or add a profile fact with conflict resolution.
        New values always override old values (conflict handling).
        
        Args:
            key: Fact key (e.g., 'name', 'allergy', 'preference')
            value: Fact value
            metadata: Optional metadata (timestamp, source, etc.)
        """
        fact_entry = {
            "value": value,
            "updated_at": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        # Conflict resolution: new fact overwrites old fact
        if key in self.profile:
            old_value = self.profile[key].get('value')
            print(f"[Profile] Updating '{key}': '{old_value}' -> '{value}'")
        
        self.profile[key] = fact_entry
        self._save()
    
    def update_multiple_facts(self, facts: Dict[str, Any]):
        """
        Update multiple facts at once.
        
        Args:
            facts: Dictionary of key-value pairs to update
        """
        for key, value in facts.items():
            self.update_fact(key, value)
    
    def get_fact(self, key: str) -> Optional[Any]:
        """
        Retrieve a specific fact value.
        
        Args:
            key: Fact key
            
        Returns:
            Fact value or None if not found
        """
        fact_entry = self.profile.get(key)
        if fact_entry:
            return fact_entry.get('value')
        return None
    
    def get_fact_with_metadata(self, key: str) -> Optional[Dict]:
        """Get fact with full metadata (value, timestamp, etc.)"""
        return self.profile.get(key)
    
    def get_all_facts(self) -> Dict[str, Any]:
        """
        Retrieve all profile facts (values only, no metadata).
        
        Returns:
            Dictionary of key-value pairs
        """
        return {key: entry.get('value') for key, entry in self.profile.items()}
    
    def get_all_facts_with_metadata(self) -> Dict:
        """Get all facts with full metadata"""
        return self.profile.copy()
    
    def delete_fact(self, key: str) -> bool:
        """
        Delete a specific fact (for privacy/GDPR compliance).
        
        Args:
            key: Fact key to delete
            
        Returns:
            True if deleted, False if key not found
        """
        if key in self.profile:
            del self.profile[key]
            self._save()
            print(f"[Profile] Deleted fact: '{key}'")
            return True
        return False
    
    def clear_all(self):
        """Clear all profile data (for testing or user request)"""
        self.profile = {}
        self._save()
        print("[Profile] All facts cleared")
    
    def search_facts(self, keyword: str) -> Dict[str, Any]:
        """
        Search facts by keyword in key or value.
        
        Args:
            keyword: Search term
            
        Returns:
            Dictionary of matching facts
        """
        keyword_lower = keyword.lower()
        results = {}
        
        for key, entry in self.profile.items():
            value = str(entry.get('value', '')).lower()
            if keyword_lower in key.lower() or keyword_lower in value:
                results[key] = entry.get('value')
        
        return results
    
    def get_profile_summary(self) -> str:
        """Get a human-readable summary of the profile"""
        if not self.profile:
            return "No profile information stored"
        
        summary = []
        for key, entry in self.profile.items():
            value = entry.get('value')
            summary.append(f"- {key}: {value}")
        
        return "\n".join(summary)
