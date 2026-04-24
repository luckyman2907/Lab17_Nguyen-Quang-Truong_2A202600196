"""Unit tests for memory backends"""
import pytest
import os
from pathlib import Path
from src.memory.short_term import ShortTermMemory
from src.memory.long_term_profile import LongTermProfileMemory
from src.memory.episodic import EpisodicMemory
from src.memory.semantic import SemanticMemory

# Test data directory
TEST_DATA_DIR = Path("data/test")
TEST_DATA_DIR.mkdir(parents=True, exist_ok=True)

class TestShortTermMemory:
    """Test suite for short-term memory"""
    
    def test_sliding_window(self):
        """Test sliding window keeps only max_messages"""
        stm = ShortTermMemory(max_messages=3)
        stm.add_message('user', 'Message 1')
        stm.add_message('assistant', 'Response 1')
        stm.add_message('user', 'Message 2')
        stm.add_message('assistant', 'Response 2')
        
        messages = stm.get_messages()
        assert len(messages) == 3  # Should keep only last 3
        assert messages[0]['content'] == 'Response 1'  # First message dropped
    
    def test_get_last_user_message(self):
        """Test retrieving last user message"""
        stm = ShortTermMemory()
        stm.add_message('user', 'Hello')
        stm.add_message('assistant', 'Hi')
        stm.add_message('user', 'How are you?')
        
        last_user = stm.get_last_user_message()
        assert last_user == 'How are you?'
    
    def test_clear(self):
        """Test clearing short-term memory"""
        stm = ShortTermMemory()
        stm.add_message('user', 'Test')
        stm.clear()
        assert len(stm.get_messages()) == 0
    
    def test_count_messages(self):
        """Test message counting"""
        stm = ShortTermMemory()
        stm.add_message('user', 'Test 1')
        stm.add_message('assistant', 'Response 1')
        assert stm.count_messages() == 2

class TestLongTermProfile:
    """Test suite for long-term profile memory"""
    
    def setup_method(self):
        """Setup test profile"""
        self.profile = LongTermProfileMemory(
            storage_path=str(TEST_DATA_DIR / "test_profile.json")
        )
        self.profile.clear_all()
    
    def test_update_fact(self):
        """Test updating profile facts"""
        self.profile.update_fact('name', 'Linh')
        assert self.profile.get_fact('name') == 'Linh'
    
    def test_conflict_resolution(self):
        """Test conflict handling - new fact overwrites old"""
        # Initial fact
        self.profile.update_fact('allergy', 'sữa bò')
        assert self.profile.get_fact('allergy') == 'sữa bò'
        
        # Update with new fact (conflict resolution)
        self.profile.update_fact('allergy', 'đậu nành')
        assert self.profile.get_fact('allergy') == 'đậu nành'
        
        # Verify old value is completely replaced
        all_facts = self.profile.get_all_facts()
        assert all_facts['allergy'] == 'đậu nành'
        assert 'sữa bò' not in str(all_facts)
    
    def test_update_multiple_facts(self):
        """Test updating multiple facts at once"""
        facts = {
            'name': 'Minh',
            'city': 'Hà Nội',
            'language': 'Python'
        }
        self.profile.update_multiple_facts(facts)
        
        assert self.profile.get_fact('name') == 'Minh'
        assert self.profile.get_fact('city') == 'Hà Nội'
        assert self.profile.get_fact('language') == 'Python'
    
    def test_delete_fact(self):
        """Test deleting a fact"""
        self.profile.update_fact('temp', 'value')
        assert self.profile.delete_fact('temp') == True
        assert self.profile.get_fact('temp') is None
    
    def test_search_facts(self):
        """Test searching facts by keyword"""
        self.profile.update_fact('name', 'Linh')
        self.profile.update_fact('hobby', 'coding')
        
        results = self.profile.search_facts('Linh')
        assert 'name' in results
    
    def test_persistence(self):
        """Test that facts persist across instances"""
        self.profile.update_fact('persistent', 'value')
        
        # Create new instance with same storage
        new_profile = LongTermProfileMemory(
            storage_path=str(TEST_DATA_DIR / "test_profile.json")
        )
        assert new_profile.get_fact('persistent') == 'value'

class TestEpisodicMemory:
    """Test suite for episodic memory"""
    
    def setup_method(self):
        """Setup test episodic memory"""
        self.episodic = EpisodicMemory(
            storage_path=str(TEST_DATA_DIR / "test_episodes.json")
        )
        self.episodic.clear_all()
    
    def test_add_episode(self):
        """Test adding episodes"""
        self.episodic.add_episode(
            'task_completed',
            'Fixed Docker issue',
            'Success'
        )
        
        episodes = self.episodic.get_all_episodes()
        assert len(episodes) == 1
        assert episodes[0]['event_type'] == 'task_completed'
        assert episodes[0]['description'] == 'Fixed Docker issue'
    
    def test_get_recent_episodes(self):
        """Test retrieving recent episodes"""
        for i in range(5):
            self.episodic.add_episode(f'event_{i}', f'Description {i}')
        
        recent = self.episodic.get_recent_episodes(limit=3)
        assert len(recent) == 3
        assert recent[-1]['event_type'] == 'event_4'  # Most recent
    
    def test_search_episodes(self):
        """Test searching episodes by keyword"""
        self.episodic.add_episode('error', 'Docker connection failed')
        self.episodic.add_episode('success', 'Python script completed')
        
        docker_episodes = self.episodic.search_episodes('Docker')
        assert len(docker_episodes) == 1
        assert 'Docker' in docker_episodes[0]['description']
    
    def test_get_episodes_by_type(self):
        """Test filtering episodes by type"""
        self.episodic.add_episode('error', 'Error 1')
        self.episodic.add_episode('error', 'Error 2')
        self.episodic.add_episode('success', 'Success 1')
        
        errors = self.episodic.get_episodes_by_type('error')
        assert len(errors) == 2
    
    def test_delete_episode(self):
        """Test deleting an episode"""
        self.episodic.add_episode('test', 'Test episode')
        episodes = self.episodic.get_all_episodes()
        episode_id = episodes[0]['id']
        
        assert self.episodic.delete_episode(episode_id) == True
        assert len(self.episodic.get_all_episodes()) == 0
    
    def test_statistics(self):
        """Test episode statistics"""
        self.episodic.add_episode('error', 'Error 1')
        self.episodic.add_episode('error', 'Error 2')
        self.episodic.add_episode('success', 'Success 1')
        
        stats = self.episodic.get_statistics()
        assert stats['total'] == 3
        assert stats['by_type']['error'] == 2
        assert stats['by_type']['success'] == 1

class TestSemanticMemory:
    """Test suite for semantic memory"""
    
    def setup_method(self):
        """Setup test semantic memory"""
        self.semantic = SemanticMemory(
            storage_path=str(TEST_DATA_DIR / "test_semantic.json")
        )
        self.semantic.clear_all()
    
    def test_add_knowledge(self):
        """Test adding knowledge"""
        self.semantic.add_knowledge(
            'Docker uses service names for container communication',
            category='docker',
            tags=['Docker', 'networking']
        )
        
        all_knowledge = self.semantic.get_all_knowledge()
        assert len(all_knowledge) == 1
    
    def test_search_keyword_matching(self):
        """Test keyword-based search"""
        self.semantic.add_knowledge(
            'LangGraph is a framework for building stateful agents',
            category='langgraph'
        )
        self.semantic.add_knowledge(
            'Docker uses service names for container communication',
            category='docker'
        )
        
        results = self.semantic.search('docker service', top_k=2)
        assert len(results) > 0
        assert 'Docker' in results[0]
    
    def test_search_relevance_scoring(self):
        """Test that search returns most relevant results first"""
        self.semantic.add_knowledge(
            'Python is a programming language',
            category='python'
        )
        self.semantic.add_knowledge(
            'Python is great for AI and data science',
            category='python'
        )
        
        results = self.semantic.search('Python AI', top_k=1)
        assert 'AI' in results[0]  # More relevant result
    
    def test_search_by_category(self):
        """Test filtering by category"""
        self.semantic.add_knowledge('Docker fact', category='docker')
        self.semantic.add_knowledge('Python fact', category='python')
        
        docker_knowledge = self.semantic.get_by_category('docker')
        assert len(docker_knowledge) == 1
        assert 'Docker' in docker_knowledge[0]
    
    def test_search_by_tag(self):
        """Test filtering by tag"""
        self.semantic.add_knowledge(
            'AI knowledge',
            tags=['AI', 'machine-learning']
        )
        
        ai_knowledge = self.semantic.get_by_tag('AI')
        assert len(ai_knowledge) == 1
    
    def test_update_knowledge(self):
        """Test updating existing knowledge"""
        self.semantic.add_knowledge('Old content')
        entries = self.semantic.get_all_entries()
        knowledge_id = entries[0]['id']
        
        self.semantic.update_knowledge(knowledge_id, 'New content')
        updated = self.semantic.get_all_knowledge()
        assert 'New content' in updated[0]
    
    def test_delete_knowledge(self):
        """Test deleting knowledge"""
        self.semantic.add_knowledge('Test knowledge')
        entries = self.semantic.get_all_entries()
        knowledge_id = entries[0]['id']
        
        assert self.semantic.delete_knowledge(knowledge_id) == True
        assert len(self.semantic.get_all_knowledge()) == 0
    
    def test_access_count_tracking(self):
        """Test that access count is tracked"""
        self.semantic.add_knowledge('Test content', category='test')
        
        # Search multiple times
        self.semantic.search('test', top_k=1)
        self.semantic.search('test', top_k=1)
        
        entries = self.semantic.get_all_entries()
        assert entries[0]['access_count'] == 2
    
    def test_statistics(self):
        """Test knowledge base statistics"""
        self.semantic.add_knowledge('Docker fact', category='docker')
        self.semantic.add_knowledge('Python fact', category='python')
        self.semantic.add_knowledge('Another Python fact', category='python')
        
        stats = self.semantic.get_statistics()
        assert stats['total'] == 3
        assert stats['by_category']['python'] == 2
        assert stats['by_category']['docker'] == 1

class TestIntegration:
    """Integration tests for all memory types working together"""
    
    def test_full_memory_stack(self):
        """Test all 4 memory types working together"""
        # Initialize all memories
        stm = ShortTermMemory(max_messages=10)
        profile = LongTermProfileMemory(
            storage_path=str(TEST_DATA_DIR / "integration_profile.json")
        )
        episodic = EpisodicMemory(
            storage_path=str(TEST_DATA_DIR / "integration_episodes.json")
        )
        semantic = SemanticMemory(
            storage_path=str(TEST_DATA_DIR / "integration_semantic.json")
        )
        
        # Clear all
        profile.clear_all()
        episodic.clear_all()
        semantic.clear_all()
        
        # Simulate conversation
        stm.add_message('user', 'Tôi tên là Linh')
        profile.update_fact('name', 'Linh')
        
        stm.add_message('user', 'Tôi gặp lỗi Docker')
        episodic.add_episode('problem', 'Docker error encountered')
        
        semantic.add_knowledge('Docker uses service names', category='docker')
        
        # Verify all memories are populated
        assert stm.count_messages() == 2
        assert profile.get_fact('name') == 'Linh'
        assert len(episodic.get_all_episodes()) == 1
        assert len(semantic.get_all_knowledge()) == 1

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
