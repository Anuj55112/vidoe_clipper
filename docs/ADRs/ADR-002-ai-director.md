# ADR-002: AI Director & LLM Adapters

## Status
Approved

## Context
The AI Director coordinates all analytical tasks (analyzing transcripts, selecting candidates, planning cuts/zooms/B-roll). We need an LLM model choice and routing mechanism.

## Decision
We default the AI Director's orchestration models to **Google's Gemini Flash** because it offers high speed, low cost, and a large context window.

However, we will not hardcode Gemini. We will construct an **`LLMProvider` interface** to support interchangeable adapters.

```
Settings -> AI Provider -> Choose:
○ Gemini Flash (Default, fast & cheap)
○ OpenAI GPT-5.5 (Premium quality)
○ Local Ollama (100% offline & private)
```

## Consequences
* **Pros**:
  * Users can select models depending on speed, privacy, and budget.
  * Allows offline-only execution via Ollama (e.g. running Llama3 locally).
* **Cons**:
  * Different models return varied response structures, requiring strict schema validations in the adapter layer.
