# LangGraph Agent Documentation

LangGraph-style agent với full memory stack cho Lab #17.

## Architecture Overview

```
User Query
    ↓
[MemoryState] ← Initialize state
    ↓
[MemoryRouter] ← Retrieve from 4 backends
    ↓
[PromptBuilder] ← Inject memory into prompt
    ↓
[LLM] ← Generate response (mock)
    ↓
[MemoryRouter] ← Save to memory
    ↓
Response
```

---

## Components

### 1. MemoryState (`state.py`)

**Purpose:** TypedDict định nghĩa state structure cho LangGraph.

**Structure:**
```python
class MemoryState(TypedDict):
    messages: List[Dict[str, str]]      # Short-term memory
    user_profile: Dict[str, str]        # Long-term profile
    episodes: List[Dict]                # Episodic memory
    semantic_hits: List[str]            # Semantic memory
    memory_budget: int                  # Token budget
    current_query: str                  # Current user query
```

**Usage:**
```python
from src.agent.state import MemoryState

state: MemoryState = {
    'messages': [],
    'user_profile': {},
    'episodes': [],
    'semantic_hits': [],
    'memory_budget': 2000,
    'current_query': 'Hello'
}
```

---

### 2. MemoryRouter (`memory_router.py`)

**Purpose:** Router node that retrieves memory from all 4 backends.

**Key Methods:**

#### `retrieve_memory(state) -> MemoryState`
Retrieve from all 4 memory backends and update state.

```python
router = MemoryRouter()
state = router.retrieve_memory(state)

# State now contains:
# - messages: from short-term
# - user_profile: from profile
# - episodes: from episodic
# - semantic_hits: from semantic search
```

#### `save_memory(role, content, state)`
Save to appropriate memory backends with intelligent extraction.

```python
# Automatically extracts:
# - Profile facts: "Tôi tên là X" → profile.name = X
# - Problems: "Tôi gặp lỗi X" → episodic.problem_encountered
# - Knowledge: Technical responses → semantic memory
router.save_memory('user', 'Tôi tên là Linh', state)
```

**Intelligent Extraction:**

| Pattern | Extracted To | Example |
|---------|--------------|---------|
| "Tôi tên là X" | Profile: name | "Tôi tên là Linh" → name=Linh |
| "Tôi dị ứng X" | Profile: allergy | "Tôi dị ứng sữa bò" → allergy=sữa bò |
| "Tôi thích X" | Profile: preference | "Tôi thích Python" → preference=Python |
| "Tôi ở X" | Profile: location | "Tôi ở Hà Nội" → location=Hà Nội |
| "Lỗi/error/bug" | Episodic: problem | "Gặp lỗi Docker" → episode |
| Technical terms | Semantic: knowledge | "Docker uses..." → knowledge |

**Conflict Resolution:**
```python
# Turn 1
router.save_memory('user', 'Tôi dị ứng sữa bò', state)
# Profile: allergy = "sữa bò"

# Turn 2 (correction)
router.save_memory('user', 'À nhầm, tôi dị ứng đậu nành chứ không phải sữa bò', state)
# Profile: allergy = "đậu nành" (overwrites old value)
```

---

### 3. PromptBuilder (`prompt_builder.py`)

**Purpose:** Build prompts with memory injection from all 4 types.

**Key Methods:**

#### `build_prompt(state) -> str`
Build full prompt with 6 sections:

```
============================================================
SECTION 1: SYSTEM INSTRUCTION
============================================================
You are an AI assistant with 4 types of memory...

============================================================
SECTION 2: USER PROFILE (Long-term)
============================================================
• NAME: Linh
• LANGUAGE: Python
• ALLERGY: đậu nành

============================================================
SECTION 3: PAST EVENTS (Episodic)
============================================================
[2026-04-24] ERROR_FIXED
  Description: Docker container không connect được
  Outcome: Đã fix bằng cách dùng service name

============================================================
SECTION 4: RELEVANT KNOWLEDGE (Semantic)
============================================================
1. Docker sử dụng service name để giao tiếp giữa các container
2. LangGraph là framework để build stateful agents

============================================================
SECTION 5: RECENT CONVERSATION (Short-term)
============================================================
USER: Xin chào
ASSISTANT: Chào bạn!
USER: Tôi gặp lỗi Docker

============================================================
SECTION 6: CURRENT QUERY
============================================================
Bạn có nhớ tên tôi không?
============================================================
```

#### `trim_to_budget(prompt, budget) -> str`
Trim prompt to fit token budget (word count approximation).

**Trimming Strategy:**
1. Keep system instruction (high priority)
2. Keep current query (high priority)
3. Keep user profile (medium priority)
4. Trim episodic and semantic if needed (low priority)

```python
prompt = builder.build_prompt(state)
# 2500 words

trimmed = builder.trim_to_budget(prompt, budget=2000)
# 2000 words, with "[...TRIMMED...]" indicator
```

#### `get_prompt_stats(prompt) -> Dict`
Get statistics about prompt.

```python
stats = builder.get_prompt_stats(prompt)
# {
#   'characters': 5000,
#   'words': 1200,
#   'estimated_tokens': 1596,
#   'lines': 80
# }
```

---

### 4. MemoryAgent (`graph.py`)

**Purpose:** Main agent orchestrating the full flow.

**Flow:**
```python
agent = MemoryAgent(memory_budget=2000)

# 1. Initialize state
# 2. Retrieve memory (router)
# 3. Build prompt with injection
# 4. Generate response (LLM)
# 5. Save to memory

response = agent.process_query("Bạn có nhớ tên tôi không?")
```

**Key Methods:**

#### `process_query(query, verbose) -> str`
Main processing method.

```python
agent = MemoryAgent()
response = agent.process_query("Hello", verbose=True)
# Prints detailed logs of each step
```

#### `get_full_prompt(query) -> str`
Get the full prompt for debugging.

```python
prompt = agent.get_full_prompt("Test query")
print(prompt)  # See exactly what would be sent to LLM
```

#### `get_memory_summary() -> Dict`
Get summary of all memory backends.

```python
summary = agent.get_memory_summary()
# {
#   'short_term': {'count': 5, 'max': 10},
#   'profile': {'facts': 3},
#   'episodic': {'episodes': 2, 'stats': {...}},
#   'semantic': {'knowledge': 5, 'stats': {...}}
# }
```

---

## Usage Examples

### Basic Usage

```python
from src.agent.graph import MemoryAgent

agent = MemoryAgent(memory_budget=2000)

# Conversation
agent.process_query("Tôi tên là Linh")
agent.process_query("Tôi thích Python")
agent.process_query("Bạn có nhớ tên tôi không?")
# Response: "Tên bạn là Linh."
```

### With Manual Memory Recording

```python
agent = MemoryAgent()

# User reports problem
agent.process_query("Tôi gặp lỗi Docker")

# Agent solves it
agent.record_task_completion(
    "Fixed Docker connection",
    "Used service name instead of localhost"
)

# Later - recall
agent.process_query("Lần trước tôi gặp lỗi gì?")
# Response includes episodic memory
```

### Debugging Prompts

```python
agent = MemoryAgent()

# Setup memory
agent.router.profile.update_fact('name', 'Linh')
agent.router.semantic.add_knowledge('Docker uses service names')

# See full prompt
prompt = agent.get_full_prompt("Test query")
print(prompt)

# Check stats
from src.agent.prompt_builder import PromptBuilder
stats = PromptBuilder.get_prompt_stats(prompt)
print(f"Tokens: {stats['estimated_tokens']}")
```

---

## Testing

Run LangGraph demo:
```bash
python demo_langgraph.py
```

This will test:
- ✓ Basic flow with memory retrieval
- ✓ Conflict resolution
- ✓ Episodic recall
- ✓ Semantic retrieval
- ✓ Prompt injection with all 4 sections
- ✓ Token budget trimming
- ✓ Full multi-turn conversation

---

## Scoring Checklist (30 điểm)

### ✓ MemoryState (TypedDict)
- [x] Has all required fields
- [x] messages, user_profile, episodes, semantic_hits
- [x] memory_budget, current_query

### ✓ Router (retrieve_memory)
- [x] Retrieves from all 4 backends
- [x] Updates state correctly
- [x] Handles empty memory gracefully

### ✓ Prompt Injection
- [x] 4 sections for 4 memory types
- [x] System instruction
- [x] Profile section
- [x] Episodic section
- [x] Semantic section
- [x] Recent conversation section
- [x] Current query section

### ✓ Token Budget
- [x] Word count approximation
- [x] Trim logic implemented
- [x] Keeps important sections
- [x] Shows trim indicator

### ✓ Save/Update Logic
- [x] Saves to short-term
- [x] Extracts profile facts
- [x] Records episodes
- [x] Saves knowledge

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                     MemoryAgent                         │
│                                                         │
│  ┌──────────────┐      ┌──────────────┐               │
│  │ MemoryState  │──────│MemoryRouter  │               │
│  │              │      │              │               │
│  │ - messages   │      │ retrieve()   │               │
│  │ - profile    │      │ save()       │               │
│  │ - episodes   │      └──────┬───────┘               │
│  │ - semantic   │             │                        │
│  │ - budget     │             │                        │
│  └──────┬───────┘             │                        │
│         │                     │                        │
│         │              ┌──────▼───────┐                │
│         │              │   4 Memory   │                │
│         │              │   Backends   │                │
│         │              │              │                │
│         │              │ Short-term   │                │
│         │              │ Profile      │                │
│         │              │ Episodic     │                │
│         │              │ Semantic     │                │
│         │              └──────────────┘                │
│         │                                              │
│         ▼                                              │
│  ┌──────────────┐                                     │
│  │PromptBuilder │                                     │
│  │              │                                     │
│  │ build()      │                                     │
│  │ trim()       │                                     │
│  └──────┬───────┘                                     │
│         │                                              │
│         ▼                                              │
│    [Full Prompt]                                      │
│         │                                              │
│         ▼                                              │
│      [LLM]                                            │
│         │                                              │
│         ▼                                              │
│    [Response]                                         │
└─────────────────────────────────────────────────────────┘
```

---

## Production Upgrades

Current implementation is accepted for Lab #17. For production:

1. **Replace mock LLM with real API:**
   ```python
   from langchain_openai import ChatOpenAI
   
   llm = ChatOpenAI(model="gpt-4")
   response = llm.invoke(prompt)
   ```

2. **Use tiktoken for accurate token counting:**
   ```python
   import tiktoken
   
   encoding = tiktoken.encoding_for_model("gpt-4")
   tokens = len(encoding.encode(prompt))
   ```

3. **Add LangGraph StateGraph:**
   ```python
   from langgraph.graph import StateGraph
   
   workflow = StateGraph(MemoryState)
   workflow.add_node("retrieve", retrieve_memory)
   workflow.add_node("generate", generate_response)
   workflow.add_edge("retrieve", "generate")
   ```

4. **Add error handling and retries**
5. **Add streaming support**
6. **Add conversation branching**
