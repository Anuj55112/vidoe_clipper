import pytest
from unittest.mock import MagicMock
from app.services.llm_provider import LLMProvider, FallbackLLMProvider, LLMFactory
from app.config import AppConfig

class MockSuccessProvider(LLMProvider):
    def __init__(self, response_text: str):
        self.response_text = response_text
        self.calls = 0

    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        self.calls += 1
        return self.response_text

class MockFailProvider(LLMProvider):
    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        raise RuntimeError("Mock API Call Failed.")

def test_fallback_chain_success_on_first():
    p1 = MockSuccessProvider("Result 1")
    p2 = MockSuccessProvider("Result 2")
    
    fallback = FallbackLLMProvider([p1, p2])
    res = fallback.generate("prompt", "system")
    
    assert res == "Result 1"
    assert p1.calls == 1
    assert p2.calls == 0

def test_fallback_chain_recovers_on_failure():
    p1 = MockFailProvider()
    p2 = MockSuccessProvider("Recovery Successful")
    
    fallback = FallbackLLMProvider([p1, p2])
    res = fallback.generate("prompt", "system")
    
    assert res == "Recovery Successful"
    assert p2.calls == 1

def test_fallback_chain_all_fail_raises():
    p1 = MockFailProvider()
    p2 = MockFailProvider()
    
    fallback = FallbackLLMProvider([p1, p2])
    with pytest.raises(RuntimeError) as exc_info:
        fallback.generate("prompt", "system")
        
    assert "All LLM providers in fallback chain failed" in str(exc_info.value)

def test_llm_factory_initialization_configs():
    config = MagicMock(spec=AppConfig)
    
    # Mock settings lookups
    def get_setting_mock(key, default):
        settings_dict = {
            "llm_provider": "Ollama",
            "llm_temperature": "0.7",
            "ollama_base_url": "http://localhost:11434/v1",
            "ollama_model": "llama3",
            "fallback_chain": "Gemini,OpenAI"
        }
        return settings_dict.get(key, default)
        
    config.get_setting.side_effect = get_setting_mock
    config.openai_api_key = "op_key"
    config.gemini_api_key = "gem_key"
    
    # Create single Ollama provider
    provider = LLMFactory.create_single_provider("Ollama", config)
    assert provider.__class__.__name__ == "OllamaProvider"
    assert provider.model == "llama3"
    assert provider.temperature == 0.7
    assert provider.base_url == "http://localhost:11434/v1"
