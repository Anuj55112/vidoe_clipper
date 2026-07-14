import json
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from openai import OpenAI
from app.config import AppConfig

class LLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        """Generates text completion using the underlying LLM model."""
        pass

class OpenAICompatibleProvider(LLMProvider):
    """Generic provider for APIs conforming to the OpenAI completion specification."""
    def __init__(self, api_key: str, base_url: Optional[str], model: str, temperature: float = 0.5):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.temperature = temperature

    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        # Create client. We omit base_url if None to let OpenAI fallback to default
        client_args = {"api_key": self.api_key}
        if self.base_url:
            client_args["base_url"] = self.base_url
            
        client = OpenAI(**client_args)
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        args = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature
        }
        
        if json_mode:
            args["response_format"] = {"type": "json_object"}
            
        print(f"LLM Provider: Sending request to model '{self.model}' using URL '{self.base_url or 'OpenAI Default'}'.")
        response = client.chat.completions.create(**args)
        return response.choices[0].message.content

class OpenAIProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str, model: str, temperature: float):
        super().__init__(api_key=api_key, base_url=None, model=model, temperature=temperature)

class GeminiProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str, model: str, temperature: float):
        # Gemini's OpenAI-compatible endpoint
        base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
        super().__init__(api_key=api_key, base_url=base_url, model=model, temperature=temperature)

class OllamaProvider(OpenAICompatibleProvider):
    def __init__(self, base_url: str, model: str, temperature: float):
        # Ollama local endpoint, e.g., http://localhost:11434/v1
        super().__init__(api_key="ollama", base_url=base_url, model=model, temperature=temperature)

class OpenRouterProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str, model: str, temperature: float):
        base_url = "https://openrouter.ai/api/v1"
        super().__init__(api_key=api_key, base_url=base_url, model=model, temperature=temperature)

class FallbackLLMProvider(LLMProvider):
    """Wrapper that tries providers sequentially in case of failures."""
    def __init__(self, providers: List[LLMProvider]):
        if not providers:
            raise ValueError("FallbackLLMProvider requires at least one configured provider.")
        self.providers = providers

    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        last_error = None
        for i, provider in enumerate(self.providers):
            provider_name = provider.__class__.__name__
            try:
                print(f"Attempting generation with provider {i+1}/{len(self.providers)}: {provider_name}")
                return provider.generate(prompt, system_prompt, json_mode=json_mode)
            except Exception as e:
                last_error = e
                print(f"⚠️ Provider {provider_name} failed: {e}")
                # Continue to next fallback
                continue
                
        # If all failed, raise final error
        raise RuntimeError(f"All LLM providers in fallback chain failed. Last error: {last_error}")

class LLMFactory:
    @staticmethod
    def create_single_provider(provider_name: str, config: AppConfig) -> LLMProvider:
        """Instantiates a single LLM provider based on settings config."""
        temp = float(config.get_setting("llm_temperature", "0.5"))
        
        if provider_name == "OpenAI":
            api_key = config.openai_api_key
            model = config.get_setting("openai_model", "gpt-4o")
            if not api_key:
                raise ValueError("OpenAI API Key is missing.")
            return OpenAIProvider(api_key=api_key, model=model, temperature=temp)
            
        elif provider_name == "Gemini":
            api_key = config.get_setting("gemini_api_key", "")
            model = config.get_setting("gemini_model", "gemini-2.5-flash")
            if not api_key:
                raise ValueError("Gemini API Key is missing.")
            return GeminiProvider(api_key=api_key, model=model, temperature=temp)
            
        elif provider_name == "Ollama":
            base_url = config.get_setting("ollama_base_url", "http://localhost:11434/v1")
            model = config.get_setting("ollama_model", "qwen2.5:7b")
            return OllamaProvider(base_url=base_url, model=model, temperature=temp)
            
        elif provider_name == "OpenRouter":
            api_key = config.get_setting("openrouter_api_key", "")
            model = config.get_setting("openrouter_model", "google/gemini-2.5-flash")
            if not api_key:
                raise ValueError("OpenRouter API Key is missing.")
            return OpenRouterProvider(api_key=api_key, model=model, temperature=temp)
            
        else:
            raise ValueError(f"Unknown LLM provider: {provider_name}")

    @classmethod
    def create_fallback_provider(cls, db_session=None) -> LLMProvider:
        """
        Creates a FallbackLLMProvider based on the user's primary selection
        and fallback chain list in the database settings.
        """
        config = AppConfig(db_session)
        
        # Read primary provider
        primary_name = config.get_setting("llm_provider", "OpenAI")
        
        # Read fallback chain, e.g., "Gemini,OpenAI,Ollama"
        fallback_str = config.get_setting("fallback_chain", "")
        fallback_names = [x.strip() for x in fallback_str.split(",") if x.strip()]
        
        # Build ordered list of unique providers to try
        ordered_names = [primary_name]
        for name in fallback_names:
            if name not in ordered_names:
                ordered_names.append(name)
                
        providers = []
        for name in ordered_names:
            try:
                providers.append(cls.create_single_provider(name, config))
            except Exception as e:
                # If a fallback provider is missing credentials, skip it
                print(f"Skipping provider '{name}' in initialization chain: {e}")
                
        if not providers:
            # Fallback to standard OpenAI if everything failed initialization
            print("Fallback initialization failed. Falling back to default OpenAI provider configuration.")
            try:
                providers.append(cls.create_single_provider("OpenAI", config))
            except Exception:
                raise RuntimeError("No LLM provider could be initialized. Please configure keys in Settings.")
                
        return FallbackLLMProvider(providers)
