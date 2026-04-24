"""Build prompts with memory injection"""
from src.agent.state import MemoryState
from typing import Dict, List

class PromptBuilder:
    """
    Builds prompts with memory injection from all 4 memory types.
    Includes token budget management and section prioritization.
    """
    
    # Section priorities (higher = more important, kept when trimming)
    SECTION_PRIORITIES = {
        'system': 100,
        'current_query': 90,
        'user_profile': 80,
        'recent_conversation': 70,
        'episodic': 60,
        'semantic': 50
    }
    
    @staticmethod
    def build_prompt(state: MemoryState) -> str:
        """
        Build prompt with all memory sections injected.
        Each section is clearly marked for the LLM.
        
        Args:
            state: MemoryState with all memory types
            
        Returns:
            Complete prompt string with memory injection
        """
        prompt_parts = []
        
        # ============================================================
        # SECTION 1: SYSTEM INSTRUCTION
        # ============================================================
        prompt_parts.append("=" * 60)
        prompt_parts.append("SYSTEM: AI Assistant with Full Memory Stack")
        prompt_parts.append("=" * 60)
        prompt_parts.append(
            "You are an AI assistant with access to 4 types of memory:\n"
            "1. User Profile - Personal facts and preferences\n"
            "2. Past Events - Previous conversations and outcomes\n"
            "3. Knowledge Base - Domain knowledge and FAQs\n"
            "4. Recent Conversation - Current context\n\n"
            "Use this memory to provide personalized, context-aware responses."
        )
        
        # ============================================================
        # SECTION 2: USER PROFILE (Long-term memory)
        # ============================================================
        if state.get('user_profile'):
            prompt_parts.append("\n" + "=" * 60)
            prompt_parts.append("USER PROFILE")
            prompt_parts.append("=" * 60)
            for key, value in state['user_profile'].items():
                prompt_parts.append(f"• {key.upper()}: {value}")
        
        # ============================================================
        # SECTION 3: PAST EVENTS (Episodic memory)
        # ============================================================
        if state.get('episodes'):
            prompt_parts.append("\n" + "=" * 60)
            prompt_parts.append("PAST EVENTS & OUTCOMES")
            prompt_parts.append("=" * 60)
            for ep in state['episodes']:
                event_type = ep.get('event_type', 'unknown')
                description = ep.get('description', '')
                outcome = ep.get('outcome', '')
                timestamp = ep.get('timestamp', '')[:10]  # Date only
                
                prompt_parts.append(f"\n[{timestamp}] {event_type.upper()}")
                prompt_parts.append(f"  Description: {description}")
                if outcome:
                    prompt_parts.append(f"  Outcome: {outcome}")
        
        # ============================================================
        # SECTION 4: RELEVANT KNOWLEDGE (Semantic memory)
        # ============================================================
        if state.get('semantic_hits'):
            prompt_parts.append("\n" + "=" * 60)
            prompt_parts.append("RELEVANT KNOWLEDGE")
            prompt_parts.append("=" * 60)
            for i, hit in enumerate(state['semantic_hits'], 1):
                prompt_parts.append(f"\n{i}. {hit}")
        
        # ============================================================
        # SECTION 5: RECENT CONVERSATION (Short-term memory)
        # ============================================================
        if state.get('messages'):
            prompt_parts.append("\n" + "=" * 60)
            prompt_parts.append("RECENT CONVERSATION")
            prompt_parts.append("=" * 60)
            # Show last 5 messages for context
            recent_messages = state['messages'][-5:]
            for msg in recent_messages:
                role = msg['role'].upper()
                content = msg['content']
                prompt_parts.append(f"\n{role}: {content}")
        
        # ============================================================
        # SECTION 6: CURRENT QUERY
        # ============================================================
        if state.get('current_query'):
            prompt_parts.append("\n" + "=" * 60)
            prompt_parts.append("CURRENT QUERY")
            prompt_parts.append("=" * 60)
            prompt_parts.append(state['current_query'])
            prompt_parts.append("\n" + "=" * 60)
            prompt_parts.append("Please provide a response using the memory above.")
            prompt_parts.append("=" * 60)
        
        return "\n".join(prompt_parts)
    
    @staticmethod
    def build_prompt_compact(state: MemoryState) -> str:
        """
        Build a more compact prompt (for token efficiency).
        Less formatting, more concise.
        """
        parts = []
        
        parts.append("You are an AI assistant with memory.")
        
        # Profile
        if state.get('user_profile'):
            parts.append("\nProfile: " + ", ".join(
                f"{k}={v}" for k, v in state['user_profile'].items()
            ))
        
        # Episodes
        if state.get('episodes'):
            parts.append("\nPast events:")
            for ep in state['episodes']:
                parts.append(f"- {ep.get('event_type')}: {ep.get('description')[:80]}")
        
        # Knowledge
        if state.get('semantic_hits'):
            parts.append("\nKnowledge:")
            for hit in state['semantic_hits']:
                parts.append(f"- {hit[:100]}")
        
        # Conversation
        if state.get('messages'):
            parts.append("\nRecent:")
            for msg in state['messages'][-3:]:
                parts.append(f"{msg['role']}: {msg['content'][:80]}")
        
        # Query
        if state.get('current_query'):
            parts.append(f"\nQuery: {state['current_query']}")
        
        return "\n".join(parts)
    
    @staticmethod
    def trim_to_budget(prompt: str, budget: int = 2000) -> str:
        """
        Trim prompt to fit token budget using word count approximation.
        Keeps most important sections (system, query, profile).
        
        Args:
            prompt: Full prompt string
            budget: Maximum word count (approximates tokens)
            
        Returns:
            Trimmed prompt with indicator if trimmed
        """
        words = prompt.split()
        word_count = len(words)
        
        if word_count <= budget:
            return prompt
        
        # Need to trim - keep first and last parts (system + query)
        # Trim middle sections (episodic, semantic)
        
        lines = prompt.split('\n')
        
        # Always keep: system (first ~20 lines) and query (last ~10 lines)
        keep_start = 20
        keep_end = 10
        
        if len(lines) > keep_start + keep_end:
            trimmed_lines = (
                lines[:keep_start] +
                ["\n[... MEMORY TRIMMED FOR TOKEN BUDGET ...]", ""] +
                lines[-keep_end:]
            )
            trimmed_prompt = "\n".join(trimmed_lines)
            
            # Check if still too long
            if len(trimmed_prompt.split()) > budget:
                # Aggressive trim: just take first N words
                return " ".join(words[:budget]) + "\n\n[...TRIMMED...]"
            
            return trimmed_prompt
        
        # Fallback: simple word truncation
        return " ".join(words[:budget]) + "\n\n[...TRIMMED FOR TOKEN BUDGET...]"
    
    @staticmethod
    def count_words(text: str) -> int:
        """Count words in text (approximation for tokens)"""
        return len(text.split())
    
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Estimate token count (rough approximation).
        Rule of thumb: 1 token ≈ 0.75 words for English
        """
        word_count = len(text.split())
        return int(word_count * 1.33)  # words * 1.33 ≈ tokens
    
    @staticmethod
    def get_prompt_stats(prompt: str) -> Dict:
        """Get statistics about the prompt"""
        return {
            'characters': len(prompt),
            'words': PromptBuilder.count_words(prompt),
            'estimated_tokens': PromptBuilder.estimate_tokens(prompt),
            'lines': len(prompt.split('\n'))
        }
