"""
Secure API Configuration Module
Provides centralized, secure access to all API credentials
"""

import os
from dotenv import load_dotenv
from typing import Optional, Dict

# Load environment variables
load_dotenv()

class SecureAPIConfig:
    """Centralized secure configuration for all APIs"""
    
    def __init__(self):
        # Load all API keys securely
        self._keys = {
            'notion': os.getenv('NOTION_API_KEY'),
            'openai': os.getenv('OPENAI_API_KEY'),
            'openai_dspy': os.getenv('OPENAI_DSPY_KEY'),
            'azure_openai': os.getenv('AZURE_OPENAI_API_KEY'),
            'claude': os.getenv('CLAUDE_API_KEY'),
            'gemini': os.getenv('GEMINI_API_KEY'),
            'grok': os.getenv('GROK_API_KEY'),
            'perplexity': os.getenv('PERPLEXITY_API_KEY'),
            'n8n': os.getenv('N8N_API_TOKEN'),
        }
        
        # Configuration settings
        self._configs = {
            'notion_version': os.getenv('NOTION_VERSION', '2022-06-28'),
            'azure_endpoint': os.getenv('AZURE_OPENAI_ENDPOINT'),
            'azure_version': os.getenv('AZURE_OPENAI_VERSION', '2024-02-01'),
            'n8n_base_url': os.getenv('N8N_BASE_URL', 'http://localhost:5678'),
            'github_repo': os.getenv('GITHUB_REPOSITORY'),
        }
    
    def get_key(self, service: str) -> Optional[str]:
        """Securely retrieve an API key"""
        return self._keys.get(service.lower())
    
    def get_config(self, setting: str) -> Optional[str]:
        """Get a configuration setting"""
        return self._configs.get(setting)
    
    def get_headers(self, service: str) -> Dict[str, str]:
        """Get service-specific headers"""
        headers = {}
        
        if service == 'notion':
            if self._keys['notion']:
                headers = {
                    "Authorization": f"Bearer {self._keys['notion']}",
                    "Notion-Version": self._configs['notion_version'],
                    "Content-Type": "application/json"
                }
        
        elif service == 'openai':
            if self._keys['openai']:
                headers = {
                    "Authorization": f"Bearer {self._keys['openai']}",
                    "Content-Type": "application/json"
                }
        
        elif service == 'claude':
            if self._keys['claude']:
                headers = {
                    "x-api-key": self._keys['claude'],
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                }
        
        return headers
    
    def is_configured(self, service: str) -> bool:
        """Check if a service is configured"""
        return bool(self._keys.get(service.lower()))
    
    def __str__(self):
        """String representation (hides sensitive data)"""
        configured = [s for s, k in self._keys.items() if k]
        return f"SecureAPIConfig({len(configured)} services configured)"

# Create singleton instance
api_config = SecureAPIConfig()

# Export convenience functions
def get_api_key(service: str) -> Optional[str]:
    """Get an API key for a service"""
    return api_config.get_key(service)

def get_headers(service: str) -> Dict[str, str]:
    """Get headers for a service"""
    return api_config.get_headers(service)

def is_service_configured(service: str) -> bool:
    """Check if a service is configured"""
    return api_config.is_configured(service)
