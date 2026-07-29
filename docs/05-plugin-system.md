# 05 - Plugin Architecture: Abstract Providers

To prevent vendor lock-in, ScrollStop AI decouples core operations using the **Adapter Pattern**. Third-party vendors are loaded dynamically behind abstraction interfaces.

---

## 1. LLM Interface & Adapters

```python
class LLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_prompt: str, json_mode: bool = False) -> str:
        """Executes text generation on target model."""
        pass
```

### Supported Adapters
1. **GeminiAdapter**: Communicates with Google's API (`gemini-2.5-flash`).
2. **OpenAIAdapter**: Communicates with OpenAI's API (`gpt-4o` or `gpt-5.5`).
3. **ClaudeAdapter**: Communicates with Anthropic's API (`claude-3-5-sonnet`).
4. **OllamaAdapter**: Directs prompts to a local Ollama service (`llama3` or `mistral`) for 100% offline data privacy.

---

## 2. Speech-to-Text Interface & Adapters

```python
class TranscriberProvider(ABC):
    @abstractmethod
    def transcribe(self, audio_path: Path, language: str) -> Dict[str, Any]:
        """Transcribes raw WAV audio, generating word-level timestamps."""
        pass
```

### Supported Adapters
1. **LocalWhisperProvider**: Standard offline Whisper execution utilizing CPU/GPU with thread constraints.
2. **DeepgramProvider**: Fast cloud-based transcription.
3. **AssemblyAIProvider**: Cloud transcription with speech analytics features.

---

## 3. Vector Database Interface & Adapters

```python
class VectorStore(ABC):
    @abstractmethod
    def insert(self, doc_id: str, embedding: List[float], metadata: Dict[str, Any]) -> bool:
        """Saves dynamic vector document inside storage index."""
        pass

    @abstractmethod
    def search(self, query_embedding: List[float], limit: int = 10) -> List[Dict[str, Any]]:
        """Executes similarity search matching nearby vectors."""
        pass

    @abstractmethod
    def delete(self, doc_id: str) -> bool:
        """Deletes vector index from database."""
        pass
```

### Supported Adapters
1. **ChromaDBProvider (Default)**: Embedded vector database writing directly to local disk storage, supporting quick setup for desktop apps.
2. **SQLiteVSSProvider**: Core lightweight C-extension vector search for SQLite databases.
3. **PgVectorProvider**: High-scalability transition adapter when migrating the backend to enterprise clouds (AWS RDS PostgreSQL).
