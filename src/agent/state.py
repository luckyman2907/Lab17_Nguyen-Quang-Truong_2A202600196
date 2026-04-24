"""LangGraph state definition"""
from typing import TypedDict, List, Dict

class MemoryState(TypedDict):
    """State for memory-enabled agent"""
    messages: List[Dict[str, str]]
    user_profile: Dict[str, str]
    episodes: List[Dict]
    semantic_hits: List[str]
    memory_budget: int
    current_query: str
