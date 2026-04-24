"""Main entry point for memory agent"""
from src.agent.graph import MemoryAgent

def main():
    agent = MemoryAgent()
    
    print("Memory Agent Started!")
    print("Type 'exit' to quit\n")
    
    while True:
        query = input("You: ")
        if query.lower() in ['exit', 'quit']:
            break
        
        response = agent.process_query(query)
        print(f"Assistant: {response}\n")

if __name__ == "__main__":
    main()
