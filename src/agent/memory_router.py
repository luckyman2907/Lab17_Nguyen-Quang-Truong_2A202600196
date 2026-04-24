"""Memory router: Retrieve and inject memory into state"""
from typing import Dict, List
from src.memory.short_term import ShortTermMemory
from src.memory.long_term_profile import LongTermProfileMemory
from src.memory.episodic import EpisodicMemory
from src.memory.semantic import SemanticMemory
from src.agent.state import MemoryState
import re

class MemoryRouter:
    """
    Router that retrieves memory from all 4 backends and injects into state.
    This is the core component that connects memory backends to LangGraph.
    """
    
    def __init__(self):
        self.short_term = ShortTermMemory(max_messages=10)
        self.profile = LongTermProfileMemory()
        self.episodic = EpisodicMemory()
        self.semantic = SemanticMemory()
        
        print("[MemoryRouter] Initialized with 4 memory backends")
    
    def retrieve_memory(self, state: MemoryState) -> MemoryState:
        """
        Retrieve all memory types and update state.
        This is the main router function called by LangGraph.
        
        Args:
            state: Current MemoryState
            
        Returns:
            Updated MemoryState with memory from all backends
        """
        query = state.get('current_query', '')
        
        print(f"\n[MemoryRouter] Retrieving memory for query: '{query[:50]}...'")
        
        # 1. Retrieve from short-term (recent conversation)
        state['messages'] = self.short_term.get_messages()
        print(f"  ✓ Short-term: {len(state['messages'])} messages")
        
        # 2. Retrieve from long-term profile
        state['user_profile'] = self.profile.get_all_facts()
        print(f"  ✓ Profile: {len(state['user_profile'])} facts")
        
        # 3. Retrieve from episodic (recent episodes)
        state['episodes'] = self.episodic.get_recent_episodes(limit=3)
        print(f"  ✓ Episodic: {len(state['episodes'])} episodes")
        
        # 4. Retrieve from semantic (relevant knowledge)
        if query:
            state['semantic_hits'] = self.semantic.search(query, top_k=3)
        else:
            state['semantic_hits'] = []
        print(f"  ✓ Semantic: {len(state['semantic_hits'])} knowledge hits")
        
        return state
    
    def save_memory(self, role: str, content: str, state: MemoryState):
        """
        Save new information to appropriate memory backends.
        Includes intelligent extraction of facts, episodes, and knowledge.
        
        Args:
            role: 'user' or 'assistant'
            content: Message content
            state: Current state for context
        """
        # Always save to short-term
        self.short_term.add_message(role, content)
        
        if role == 'user':
            # Extract and save profile facts from user messages
            self._extract_and_save_profile_facts(content)
            
            # Detect if this is a problem/task
            if self._is_problem_statement(content):
                self.episodic.add_episode(
                    event_type='problem_encountered',
                    description=content[:200],
                    context={'source': 'user_message'}
                )
        
        elif role == 'assistant':
            # Extract knowledge from assistant responses
            self._extract_and_save_knowledge(content)
    
    def _extract_and_save_profile_facts(self, content: str):
        """
        Extract profile facts from user messages using pattern matching.
        Handles common patterns like "Tôi tên là X", "Tôi dị ứng X", etc.
        """
        content_lower = content.lower()
        
        # Skip if this is a question (contains question words or ends with ?)
        question_indicators = ['không?', 'sao?', 'gì?', 'nào?', 'đâu?', 'bao giờ?', 'thế nào?', 
                              'có phải', 'có nhớ', 'bạn biết', 'bạn có']
        if any(indicator in content_lower for indicator in question_indicators):
            return  # Don't extract from questions
        
        # Pattern: "Tôi tên là X" or "Tên tôi là X"
        name_patterns = [
            r'tôi tên là (\w+)',
            r'tên tôi là (\w+)',
            r'mình tên là (\w+)',
            r'tên mình là (\w+)',
            r'i am (\w+)',
            r'my name is (\w+)'
        ]
        for pattern in name_patterns:
            match = re.search(pattern, content_lower)
            if match:
                name = match.group(1).capitalize()
                self.profile.update_fact('name', name)
                print(f"  [Profile] Extracted name: {name}")
                return
        
        # Pattern: "Tôi dị ứng X"
        allergy_patterns = [
            r'tôi dị ứng (.+?)(?:\.|$|,)',
            r'mình dị ứng (.+?)(?:\.|$|,)',
            r'i am allergic to (.+?)(?:\.|$|,)'
        ]
        for pattern in allergy_patterns:
            match = re.search(pattern, content_lower)
            if match:
                allergy = match.group(1).strip()
                # Handle corrections: "không phải X"
                if 'không phải' in allergy or 'chứ không' in content_lower:
                    # Extract the correct allergy after "không phải"
                    correction_match = re.search(r'dị ứng (.+?)(?:\s+chứ|\s+không)', content_lower)
                    if correction_match:
                        allergy = correction_match.group(1).strip()
                self.profile.update_fact('allergy', allergy)
                print(f"  [Profile] Extracted allergy: {allergy}")
                return
        
        # Pattern: "Tôi thích X"
        preference_patterns = [
            r'tôi thích (.+?)(?:\.|$|,)',
            r'mình thích (.+?)(?:\.|$|,)',
            r'i like (.+?)(?:\.|$|,)'
        ]
        for pattern in preference_patterns:
            match = re.search(pattern, content_lower)
            if match:
                preference = match.group(1).strip()
                self.profile.update_fact('preference', preference)
                print(f"  [Profile] Extracted preference: {preference}")
                return
        
        # Pattern: "Tôi ở X" or "Tôi sống ở X"
        location_patterns = [
            r'tôi ở (.+?)(?:\.|$|,)',
            r'tôi sống ở (.+?)(?:\.|$|,)',
            r'mình ở (.+?)(?:\.|$|,)',
            r'i live in (.+?)(?:\.|$|,)'
        ]
        for pattern in location_patterns:
            match = re.search(pattern, content_lower)
            if match:
                location = match.group(1).strip()
                self.profile.update_fact('location', location)
                print(f"  [Profile] Extracted location: {location}")
                return
    
    def _is_problem_statement(self, content: str) -> bool:
        """Detect if message is a problem/error statement"""
        problem_keywords = [
            'lỗi', 'error', 'bug', 'không hoạt động', 'không chạy',
            'gặp vấn đề', 'không connect', 'failed', 'issue'
        ]
        content_lower = content.lower()
        return any(keyword in content_lower for keyword in problem_keywords)
    
    def _extract_and_save_knowledge(self, content: str):
        """
        Extract knowledge from assistant responses.
        Saves technical facts and solutions to semantic memory.
        """
        # Simple heuristic: if response contains technical terms, save as knowledge
        technical_keywords = [
            'docker', 'python', 'langgraph', 'redis', 'database',
            'framework', 'api', 'service', 'container', 'memory'
        ]
        
        content_lower = content.lower()
        if any(keyword in content_lower for keyword in technical_keywords):
            # Extract category from content
            category = 'general'
            for keyword in technical_keywords:
                if keyword in content_lower:
                    category = keyword
                    break
            
            # Only save if content is substantial (not just "ok" or short responses)
            if len(content) > 30:
                self.semantic.add_knowledge(
                    content=content[:500],  # Limit length
                    category=category,
                    tags=[category],
                    metadata={'source': 'assistant_response'}
                )
                print(f"  [Semantic] Saved knowledge in category: {category}")
    
    def record_task_completion(self, task_description: str, outcome: str):
        """
        Manually record a completed task to episodic memory.
        Used when agent successfully completes a task.
        """
        self.episodic.add_episode(
            event_type='task_completed',
            description=task_description,
            outcome=outcome,
            context={'source': 'manual'}
        )
        print(f"  [Episodic] Recorded task completion: {task_description[:50]}...")
    
    def record_learning(self, lesson: str, context: Dict = None):
        """
        Record a learning moment to episodic memory.
        Used when agent learns something new.
        """
        self.episodic.add_episode(
            event_type='learning',
            description=lesson,
            context=context or {}
        )
        print(f"  [Episodic] Recorded learning: {lesson[:50]}...")
    
    def get_memory_summary(self) -> Dict:
        """Get a summary of all memory backends"""
        return {
            'short_term': {
                'count': self.short_term.count_messages(),
                'max': self.short_term.max_messages
            },
            'profile': {
                'facts': len(self.profile.get_all_facts())
            },
            'episodic': {
                'episodes': self.episodic.count_episodes(),
                'stats': self.episodic.get_statistics()
            },
            'semantic': {
                'knowledge': len(self.semantic.get_all_knowledge()),
                'stats': self.semantic.get_statistics()
            }
        }
    
    def clear_all_memory(self):
        """Clear all memory backends (for testing or user request)"""
        self.short_term.clear()
        self.profile.clear_all()
        self.episodic.clear_all()
        self.semantic.clear_all()
        print("[MemoryRouter] All memory cleared")
