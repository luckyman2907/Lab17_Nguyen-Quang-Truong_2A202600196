"""Ollama LLM client for agent"""
import os
import requests
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class OllamaClient:
    """Client for Ollama LLM hosted on Google Colab"""
    
    def __init__(self, base_url: str = None, model: str = None):
        """
        Initialize Ollama client.
        
        Args:
            base_url: Ollama API base URL (from .env or parameter)
            model: Model name to use (auto-detect if None)
        """
        self.base_url = base_url or os.getenv('LLM_LINK')
        
        if not self.base_url:
            raise ValueError("LLM_LINK not found in .env file")
        
        # Remove /v1 suffix if present for Ollama
        if self.base_url.endswith('/v1'):
            self.base_url = self.base_url[:-3]
        
        # Auto-detect model if not specified
        if model is None:
            self.model = self._detect_model()
        else:
            self.model = model
        
        print(f"[OllamaClient] Initialized with URL: {self.base_url}")
        print(f"[OllamaClient] Using model: {self.model}")
    
    def _detect_model(self) -> str:
        """Auto-detect available model from server"""
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            models = response.json().get('models', [])
            if models:
                model_name = models[0].get('name', 'llama3.2')
                print(f"[OllamaClient] Auto-detected model: {model_name}")
                return model_name
            else:
                print(f"[OllamaClient] No models found, using default: llama3.2")
                return "llama3.2"
        except Exception as e:
            print(f"[OllamaClient] Failed to detect model: {e}, using default: llama3.2")
            return "llama3.2"
    
    def generate(self, prompt: str, max_tokens: int = 500, temperature: float = 0.7) -> str:
        """
        Generate response from Ollama.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated text response
        """
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        try:
            response = requests.post(url, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result.get('response', '').strip()
            
        except requests.exceptions.Timeout:
            print("[OllamaClient] Request timeout")
            return "Xin lỗi, tôi mất quá nhiều thời gian để xử lý. Vui lòng thử lại."
        
        except requests.exceptions.RequestException as e:
            print(f"[OllamaClient] Error: {e}")
            return f"Xin lỗi, tôi gặp lỗi khi xử lý: {str(e)}"
    
    def chat(self, messages: list, max_tokens: int = 500, temperature: float = 0.7) -> str:
        """
        Chat completion with Ollama.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated response
        """
        url = f"{self.base_url}/api/chat"
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        try:
            response = requests.post(url, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            message = result.get('message', {})
            return message.get('content', '').strip()
            
        except requests.exceptions.Timeout:
            print("[OllamaClient] Request timeout")
            return "Xin lỗi, tôi mất quá nhiều thời gian để xử lý. Vui lòng thử lại."
        
        except requests.exceptions.RequestException as e:
            print(f"[OllamaClient] Error: {e}")
            return f"Xin lỗi, tôi gặp lỗi khi xử lý: {str(e)}"
    
    def test_connection(self) -> bool:
        """Test connection to Ollama server"""
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            models = response.json().get('models', [])
            print(f"[OllamaClient] Connection successful!")
            print(f"[OllamaClient] Available models: {[m.get('name') for m in models]}")
            return True
            
        except Exception as e:
            print(f"[OllamaClient] Connection failed: {e}")
            return False
