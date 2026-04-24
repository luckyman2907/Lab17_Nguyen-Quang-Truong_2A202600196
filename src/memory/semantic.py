"""Semantic memory: Knowledge base with vector search"""
from typing import List, Dict, Optional
import json
from pathlib import Path
from datetime import datetime

class SemanticMemory:
    """
    Semantic memory for storing and retrieving knowledge.
    Uses keyword-based search (can be upgraded to Chroma/FAISS for vector search).
    Suitable for: FAQs, documentation, learned facts, domain knowledge.
    """
    
    def __init__(self, storage_path: str = "data/semantic.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.knowledge_base = self._load()
    
    def _load(self) -> List[Dict]:
        """Load knowledge base from storage"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print(f"Warning: Could not parse {self.storage_path}, starting fresh")
                return []
        return []
    
    def _save(self):
        """Save knowledge base to storage"""
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.knowledge_base, f, ensure_ascii=False, indent=2)
    
    def add_knowledge(self, 
                     content: str, 
                     category: str = "general",
                     tags: List[str] = None,
                     metadata: Dict = None):
        """
        Add knowledge to semantic memory.
        
        Args:
            content: Knowledge content (fact, FAQ answer, documentation)
            category: Category/topic (e.g., 'docker', 'python', 'faq')
            tags: List of tags for better retrieval
            metadata: Additional metadata (source, confidence, etc.)
        """
        entry = {
            "id": len(self.knowledge_base) + 1,
            "content": content,
            "category": category,
            "tags": tags or [],
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat(),
            "access_count": 0  # Track how often this knowledge is retrieved
        }
        self.knowledge_base.append(entry)
        self._save()
        print(f"[Semantic] Added knowledge #{entry['id']} in category '{category}'")
    
    def search(self, query: str, top_k: int = 3, category: str = None) -> List[str]:
        """
        Search knowledge base using keyword matching.
        
        Args:
            query: Search query
            top_k: Number of results to return
            category: Optional category filter
            
        Returns:
            List of matching knowledge content strings
        """
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        # Score each entry based on keyword matches
        scored_results = []
        
        for entry in self.knowledge_base:
            # Filter by category if specified
            if category and entry.get('category') != category:
                continue
            
            content = entry['content'].lower()
            tags = [tag.lower() for tag in entry.get('tags', [])]
            entry_category = entry.get('category', '').lower()
            
            # Calculate relevance score
            score = 0
            
            # Exact phrase match (highest score)
            if query_lower in content:
                score += 10
            
            # Word matches in content
            content_words = set(content.split())
            matching_words = query_words & content_words
            score += len(matching_words) * 2
            
            # Tag matches
            for tag in tags:
                if any(word in tag for word in query_words):
                    score += 3
            
            # Category match
            if any(word in entry_category for word in query_words):
                score += 2
            
            if score > 0:
                scored_results.append((score, entry))
        
        # Sort by score (descending) and return top_k
        scored_results.sort(key=lambda x: x[0], reverse=True)
        
        results = []
        for score, entry in scored_results[:top_k]:
            # Update access count
            entry['access_count'] = entry.get('access_count', 0) + 1
            results.append(entry['content'])
        
        if results:
            self._save()  # Save updated access counts
        
        return results
    
    def search_with_metadata(self, query: str, top_k: int = 3) -> List[Dict]:
        """Search and return full entries with metadata"""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scored_results = []
        
        for entry in self.knowledge_base:
            content = entry['content'].lower()
            score = 0
            
            if query_lower in content:
                score += 10
            
            content_words = set(content.split())
            matching_words = query_words & content_words
            score += len(matching_words) * 2
            
            if score > 0:
                scored_results.append((score, entry))
        
        scored_results.sort(key=lambda x: x[0], reverse=True)
        return [entry for score, entry in scored_results[:top_k]]
    
    def get_by_category(self, category: str) -> List[str]:
        """Get all knowledge in a specific category"""
        return [entry['content'] for entry in self.knowledge_base 
                if entry.get('category') == category]
    
    def get_by_tag(self, tag: str) -> List[str]:
        """Get all knowledge with a specific tag"""
        return [entry['content'] for entry in self.knowledge_base 
                if tag in entry.get('tags', [])]
    
    def get_all_knowledge(self) -> List[str]:
        """Retrieve all knowledge content"""
        return [entry['content'] for entry in self.knowledge_base]
    
    def get_all_entries(self) -> List[Dict]:
        """Retrieve all knowledge entries with metadata"""
        return self.knowledge_base.copy()
    
    def delete_knowledge(self, knowledge_id: int) -> bool:
        """
        Delete knowledge by ID.
        
        Args:
            knowledge_id: Knowledge entry ID
            
        Returns:
            True if deleted, False if not found
        """
        for i, entry in enumerate(self.knowledge_base):
            if entry.get('id') == knowledge_id:
                del self.knowledge_base[i]
                self._save()
                print(f"[Semantic] Deleted knowledge #{knowledge_id}")
                return True
        return False
    
    def update_knowledge(self, knowledge_id: int, new_content: str) -> bool:
        """
        Update existing knowledge content.
        
        Args:
            knowledge_id: Knowledge entry ID
            new_content: New content
            
        Returns:
            True if updated, False if not found
        """
        for entry in self.knowledge_base:
            if entry.get('id') == knowledge_id:
                entry['content'] = new_content
                entry['updated_at'] = datetime.now().isoformat()
                self._save()
                print(f"[Semantic] Updated knowledge #{knowledge_id}")
                return True
        return False
    
    def clear_all(self):
        """Clear all knowledge"""
        self.knowledge_base = []
        self._save()
        print("[Semantic] All knowledge cleared")
    
    def get_statistics(self) -> Dict:
        """Get statistics about knowledge base"""
        if not self.knowledge_base:
            return {
                "total": 0,
                "by_category": {},
                "most_accessed": []
            }
        
        stats = {
            "total": len(self.knowledge_base),
            "by_category": {},
            "most_accessed": []
        }
        
        # Count by category
        for entry in self.knowledge_base:
            category = entry.get('category', 'unknown')
            stats["by_category"][category] = stats["by_category"].get(category, 0) + 1
        
        # Most accessed knowledge
        sorted_by_access = sorted(
            self.knowledge_base, 
            key=lambda x: x.get('access_count', 0), 
            reverse=True
        )
        stats["most_accessed"] = [
            {
                "id": entry['id'],
                "content": entry['content'][:50] + "...",
                "access_count": entry.get('access_count', 0)
            }
            for entry in sorted_by_access[:5]
        ]
        
        return stats
    
    def get_knowledge_summary(self) -> str:
        """Get a human-readable summary of knowledge base"""
        if not self.knowledge_base:
            return "No knowledge stored"
        
        stats = self.get_statistics()
        summary = [f"Total knowledge entries: {stats['total']}"]
        
        if stats['by_category']:
            summary.append("\nBy category:")
            for category, count in stats['by_category'].items():
                summary.append(f"  - {category}: {count}")
        
        return "\n".join(summary)
