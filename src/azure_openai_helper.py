# azure_openai_helper.py
"""
Azure OpenAI Connection Helper for MR Review Contest
This file is PRE-PROVIDED to contestants - DO NOT MODIFY
"""

import os
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

class AzureOpenAIHelper:
    """Helper class to connect to Azure OpenAI Service"""
    
    def __init__(self):
        self.endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self.api_key = os.getenv("AZURE_OPENAI_API_KEY")
        self.deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4")
        self.api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview")
        
        if not self.endpoint or not self.api_key:
            raise ValueError("Azure OpenAI credentials not found. Check .env file.")
        
        self.client = AzureOpenAI(
            azure_endpoint=self.endpoint,
            api_key=self.api_key,
            api_version=self.api_version
        )
    
    def call_llm(self, prompt: str, system_message: str = None, max_tokens: int = 1000) -> str:
        """
        Call Azure OpenAI with a prompt
        
        Args:
            prompt: The user prompt
            system_message: Optional system message
            max_tokens: Maximum tokens in response
            
        Returns:
            LLM response as string
        """
        messages = []
        
        if system_message:
            messages.append({"role": "system", "content": system_message})
        
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7
            )
            return response.choices.message.content
        except Exception as e:
            return f"Error calling Azure OpenAI: {str(e)}"
    
    def call_llm_with_history(self, messages: list, max_tokens: int = 1000) -> str:
        """
        Call Azure OpenAI with full message history
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens in response
            
        Returns:
            LLM response as string
        """
        try:
            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7
            )
            return response.choices.message.content
        except Exception as e:
            return f"Error calling Azure OpenAI: {str(e)}"
