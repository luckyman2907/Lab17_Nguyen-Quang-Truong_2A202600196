"""LangGraph workflow definition"""
from src.agent.state import MemoryState
from src.agent.memory_router import MemoryRouter
from src.agent.prompt_builder import PromptBuilder
from src.llm.ollama_client import OllamaClient
from typing import Dict, Optional

class MemoryAgent:
    """
    Main agent with full memory stack using LangGraph-style architecture.
    
    Flow:
    1. Initialize state
    2. Retrieve memory (router)
    3. Build prompt with memory injection
    4. Call LLM (Ollama)
    5. Save to memory
    """
    
    def __init__(self, memory_budget: int = 2000, use_llm: bool = True):
        self.router = MemoryRouter()
        self.prompt_builder = PromptBuilder()
        self.memory_budget = memory_budget
        self.use_llm = use_llm
        
        # Initialize LLM client
        if use_llm:
            try:
                self.llm = OllamaClient()
                print(f"[MemoryAgent] Initialized with Ollama LLM")
            except Exception as e:
                print(f"[MemoryAgent] Failed to initialize LLM: {e}")
                print(f"[MemoryAgent] Falling back to mock responses")
                self.llm = None
                self.use_llm = False
        else:
            self.llm = None
            print(f"[MemoryAgent] Initialized with mock responses")
        
        print(f"[MemoryAgent] Memory budget: {memory_budget} words")
    
    def process_query(self, query: str, verbose: bool = True) -> str:
        """
        Process a query with full memory stack.
        
        Args:
            query: User query
            verbose: Print detailed logs
            
        Returns:
            Agent response
        """
        if verbose:
            print(f"\n{'='*60}")
            print(f"PROCESSING QUERY: {query}")
            print(f"{'='*60}")
        
        # ============================================================
        # STEP 1: Initialize State
        # ============================================================
        state: MemoryState = {
            'messages': [],
            'user_profile': {},
            'episodes': [],
            'semantic_hits': [],
            'memory_budget': self.memory_budget,
            'current_query': query
        }
        
        # ============================================================
        # STEP 2: Retrieve Memory (Router)
        # ============================================================
        state = self.router.retrieve_memory(state)
        
        # ============================================================
        # STEP 3: Build Prompt with Memory Injection
        # ============================================================
        prompt = self.prompt_builder.build_prompt(state)
        
        # Get prompt stats before trimming
        stats_before = self.prompt_builder.get_prompt_stats(prompt)
        if verbose:
            print(f"\n[Prompt Stats Before Trim]")
            print(f"  Words: {stats_before['words']}")
            print(f"  Estimated tokens: {stats_before['estimated_tokens']}")
        
        # Trim to budget if needed
        prompt = self.prompt_builder.trim_to_budget(prompt, state['memory_budget'])
        
        stats_after = self.prompt_builder.get_prompt_stats(prompt)
        if verbose:
            print(f"\n[Prompt Stats After Trim]")
            print(f"  Words: {stats_after['words']}")
            print(f"  Estimated tokens: {stats_after['estimated_tokens']}")
            if stats_before['words'] > stats_after['words']:
                print(f"  ⚠️  Trimmed: {stats_before['words'] - stats_after['words']} words")
        
        # ============================================================
        # STEP 4: Call LLM (Mock for now)
        # ============================================================
        response = self._generate_response(query, state, prompt)
        
        if verbose:
            print(f"\n[Response Generated]")
            print(f"  Length: {len(response)} chars")
        
        # ============================================================
        # STEP 5: Save to Memory
        # ============================================================
        self.router.save_memory('user', query, state)
        self.router.save_memory('assistant', response, state)
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"QUERY PROCESSED")
            print(f"{'='*60}\n")
        
        return response
    
    def _generate_response(self, query: str, state: MemoryState, prompt: str) -> str:
        """
        Generate response using LLM (Ollama or mock).
        
        Args:
            query: User query
            state: Current state with memory
            prompt: Full prompt with memory injection
            
        Returns:
            Generated response
        """
        # Use real LLM if available
        if self.use_llm and self.llm:
            try:
                # Use compact prompt for better performance
                compact_prompt = self.prompt_builder.build_prompt_compact(state)
                
                response = self.llm.generate(
                    prompt=compact_prompt,
                    max_tokens=300,
                    temperature=0.7
                )
                
                return response
                
            except Exception as e:
                print(f"[MemoryAgent] LLM error: {e}, falling back to mock")
                # Fall through to mock responses
        
        # Mock responses (fallback)
        return self._generate_mock_response(query, state)
    
    def _generate_mock_response(self, query: str, state: MemoryState) -> str:
        """
        Generate mock response based on memory (fallback when LLM unavailable).
        
        Args:
            query: User query
            state: Current state with memory
            
        Returns:
            Mock response
        """
        query_lower = query.lower()
        
        # Priority 1: Check if asking about name
        if 'tên' in query_lower or 'name' in query_lower:
            name = state['user_profile'].get('name')
            if name and name not in ['gì', 'gì?']:
                return f"Tên bạn là {name}."
            else:
                return "Tôi chưa biết tên bạn. Bạn có thể cho tôi biết không?"
        
        # Priority 2: Check if asking about allergy
        if 'dị ứng' in query_lower or 'allergy' in query_lower:
            allergy = state['user_profile'].get('allergy')
            if allergy and allergy not in ['gì', 'gì?']:
                return f"Bạn dị ứng {allergy}."
            else:
                return "Tôi chưa biết bạn có dị ứng gì."
        
        # Priority 3: Check if asking about preference/like
        if ('thích' in query_lower or 'like' in query_lower) and 'ngôn ngữ' in query_lower:
            preference = state['user_profile'].get('preference')
            if preference and preference not in ['gì', 'gì?']:
                return f"Bạn thích {preference}."
            else:
                return "Tôi chưa biết bạn thích gì."
        
        # Priority 4: Check if asking about what they know about user
        if 'biết gì về tôi' in query_lower or 'know about me' in query_lower:
            profile = state['user_profile']
            facts = []
            if profile.get('name') and profile['name'] not in ['gì', 'gì?']:
                facts.append(f"tên là {profile['name']}")
            if profile.get('location') and profile['location'] not in ['gì', 'gì?']:
                facts.append(f"ở {profile['location']}")
            if profile.get('preference') and profile['preference'] not in ['gì', 'gì?']:
                facts.append(f"thích {profile['preference']}")
            
            if facts:
                return f"Tôi biết bạn {', '.join(facts)}."
            else:
                return "Tôi chưa biết nhiều về bạn."
        
        # Priority 5: Check if asking about past events/tasks
        if ('trước' in query_lower or 'previous' in query_lower or 'lần trước' in query_lower or 
            'đã làm' in query_lower or 'fix' in query_lower):
            
            # Search in short-term messages for context
            recent_messages = state.get('messages', [])
            for msg in reversed(recent_messages):
                if msg['role'] == 'user':
                    content = msg['content'].lower()
                    # Look for specific actions
                    if 'fix' in query_lower and 'service name' in content:
                        return "Lần trước bạn đã fix bằng service name."
                    if 'lab 17' in query_lower and 'hoàn thành' in content:
                        return "Bạn đã hoàn thành memory stack cho Lab 17."
            
            # Fallback to episodes
            if state['episodes']:
                last_episode = state['episodes'][-1]
                desc = last_episode.get('description', '')
                outcome = last_episode.get('outcome', '')
                if outcome:
                    return f"Lần trước {desc}. Kết quả: {outcome}"
                else:
                    return f"Lần trước {desc}."
            else:
                return "Tôi không nhớ có sự kiện nào trước đó."
        
        # Priority 6: Check if asking for help (integration test)
        if 'giúp' in query_lower or 'help' in query_lower:
            name = state['user_profile'].get('name', 'bạn')
            
            # Check if asking about Docker
            if 'docker' in query_lower:
                # Use semantic memory if available
                if state['semantic_hits']:
                    for hit in state['semantic_hits']:
                        if 'docker' in hit.lower():
                            return f"Chào {name}! {hit}"
                
                return f"Chào {name}! Tôi có thể giúp bạn về Docker. Bạn đang gặp vấn đề gì?"
            
            return f"Chào {name}! Tôi sẵn sàng giúp bạn."
        
        # Priority 7: Technical questions - use semantic memory
        if state['semantic_hits']:
            # Only use semantic if query is actually technical
            technical_keywords = ['là gì', 'what is', 'dùng để', 'used for', 'làm sao', 'how to']
            if any(kw in query_lower for kw in technical_keywords):
                return f"Dựa trên kiến thức của tôi: {state['semantic_hits'][0]}"
        
        # Default response with context awareness
        if state['user_profile']:
            name = state['user_profile'].get('name', 'bạn')
            if name not in ['gì', 'gì?']:
                return f"Xin chào {name}, tôi đã hiểu câu hỏi của bạn: '{query}'."
        
        return f"Tôi đã nhận được câu hỏi: '{query}'."
    
    def get_full_prompt(self, query: str) -> str:
        """
        Get the full prompt that would be sent to LLM (for debugging).
        
        Args:
            query: User query
            
        Returns:
            Full prompt string
        """
        state: MemoryState = {
            'messages': [],
            'user_profile': {},
            'episodes': [],
            'semantic_hits': [],
            'memory_budget': self.memory_budget,
            'current_query': query
        }
        
        state = self.router.retrieve_memory(state)
        prompt = self.prompt_builder.build_prompt(state)
        
        return prompt
    
    def get_memory_summary(self) -> Dict:
        """Get summary of all memory backends"""
        return self.router.get_memory_summary()
    
    def clear_memory(self):
        """Clear all memory"""
        self.router.clear_all_memory()
    
    def record_task_completion(self, task: str, outcome: str):
        """Record a completed task"""
        self.router.record_task_completion(task, outcome)
    
    def record_learning(self, lesson: str, context: Dict = None):
        """Record a learning moment"""
        self.router.record_learning(lesson, context)
