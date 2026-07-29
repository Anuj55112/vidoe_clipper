import json
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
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
            "temperature": self.temperature,
            "max_tokens": 200
        }
        
        if json_mode:
            args["response_format"] = {"type": "json_object"}
            
        print(f"LLM Provider: Sending request to model '{self.model}' using URL '{self.base_url or 'OpenAI Default'}'.")
        response = client.chat.completions.create(**args)
        return response.choices[0].message.content

class OpenAIProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str, model: str, temperature: float):
        super().__init__(api_key=api_key, base_url=None, model=model, temperature=temperature)

class GeminiProvider(LLMProvider):
    def __init__(self, api_keys: List[str], model: str, temperature: float):
        self.api_keys = [k.strip() for k in api_keys if k and k.strip()]
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
        self.model = model
        self.temperature = temperature

    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        if not self.api_keys:
            raise ValueError("No valid Gemini API Keys provided.")
            
        last_error = None
        for i, key in enumerate(self.api_keys):
            try:
                print(f"GeminiProvider: Sending request with API Key #{i+1}/{len(self.api_keys)}...")
                provider = OpenAICompatibleProvider(api_key=key, base_url=self.base_url, model=self.model, temperature=self.temperature)
                return provider.generate(prompt, system_prompt, json_mode=json_mode)
            except Exception as e:
                last_error = e
                print(f"⚠️ Gemini API Key #{i+1} failed ({e}). Automatically switching to backup Gemini API key...")
                
        raise RuntimeError(f"All {len(self.api_keys)} Gemini API keys failed. Last error: {last_error}")

class OllamaProvider(OpenAICompatibleProvider):
    def __init__(self, base_url: str, model: str, temperature: float):
        # Ollama local endpoint, e.g., http://localhost:11434/v1
        super().__init__(api_key="ollama", base_url=base_url, model=model, temperature=temperature)

class GroqProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile", temperature: float = 0.5):
        base_url = "https://api.groq.com/openai/v1"
        super().__init__(api_key=api_key, base_url=base_url, model=model, temperature=temperature)

    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        args = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": 1800
        }
        if json_mode:
            args["response_format"] = {"type": "json_object"}
            
        print(f"LLM Provider: Sending request to Groq model '{self.model}'.")
        response = client.chat.completions.create(**args)
        return response.choices[0].message.content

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
            for attempt in range(2):
                try:
                    print(f"Attempting generation with provider {i+1}/{len(self.providers)} ({provider_name}, try {attempt+1}/2)...")
                    return provider.generate(prompt, system_prompt, json_mode=json_mode)
                except Exception as e:
                    last_error = e
                    err_str = str(e).lower()
                    is_rate_limit = any(x in err_str for x in ["429", "rate", "quota", "resourceexhausted"])
                    print(f"⚠️ Provider {provider_name} (try {attempt+1}) failed: {e}")
                    if is_rate_limit or attempt == 1:
                        break  # Immediately switch to next provider on rate limit or max try
                    time.sleep(1.0)
                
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
            primary_key = config.gemini_api_key or ""
            secondary_key = config.gemini_api_key_secondary or ""
            
            # Combine keys from settings into list
            api_keys = []
            for k in [primary_key, secondary_key]:
                for key_part in k.split(","):
                    if key_part.strip() and key_part.strip() not in api_keys:
                        api_keys.append(key_part.strip())
                        
            model = config.get_setting("gemini_model", "gemini-2.5-flash")
            if not api_keys:
                raise ValueError("Gemini API Key is missing.")
            return GeminiProvider(api_keys=api_keys, model=model, temperature=temp)
            
        elif provider_name == "Groq":
            api_key = config.get_setting("groq_api_key", "")
            model = config.get_setting("groq_model", "llama-3.3-70b-versatile")
            if not api_key:
                raise ValueError("Groq API Key is missing.")
            return GroqProvider(api_key=api_key, model=model, temperature=temp)
            
        elif provider_name == "Ollama":
            # Disabled to prevent high CPU / MPS load and laptop crashes.
            raise ValueError("Ollama provider is disabled by system policy to prevent device crashes.")
            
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
        primary_name = config.get_setting("llm_provider", "Groq")
        
        # Read fallback chain, e.g., "Groq,Gemini,OpenRouter,OpenAI"
        fallback_str = config.get_setting("fallback_chain", "Groq,Gemini,OpenRouter,OpenAI")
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

    @classmethod
    def check_llm_availability(cls, db_session=None) -> Tuple[bool, str]:
        """
        Runs a 1-token pre-flight probe across the LLM provider chain.
        Returns (True, "OK") if an API key is active, or (False, err_msg) if all keys are rate-limited.
        """
        try:
            llm = cls.create_fallback_provider(db_session)
            llm.generate(prompt="ping", system_prompt="Reply with OK", json_mode=False)
            return True, "OK"
        except Exception as e:
            return False, str(e)
