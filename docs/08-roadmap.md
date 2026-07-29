# 08 - Operational Roadmap & Feature Dependency Graph

Evolving ScrollStop AI is organized into five sequential phases to ensure stable, incremental delivery while minimizing architectural rework.

---

## 1. Feature Dependency Graph

```mermaid
graph TD
    A[Vector Database & Abstractions] --> B[Semantic Search Library]
    A --> C[AI Director & LLM Adapters]
    C --> D[Performance Prediction Engine]
    C --> E[Hook & Zoom Planners]
    D --> F[Timeline Editor Canvas]
    E --> F
    F --> G[Event-Driven Publishing Pipeline]
    G --> H[Learning Feedback Loop Engine]
```

---

## 2. Implementation Phases

### Phase 1 — Foundation
* **Goal**: Establish core provider abstractions, local vector search, and asset directories.
* **Deliverables**:
  * Implement `VectorStore` class and `ChromaDB` provider wrapper.
  * Integrate abstract `LLMProvider` and setup Gemini/Ollama adapters.
  * Construct local Central Asset Directory database tables (`assets`).
* **Technical Dependencies**: PyTorch, ChromaDB SDK.
* **Success Metric**: Swap LLM providers from Gemini to OpenAI in settings with zero core API breaks.

### Phase 2 — Intelligence
* **Goal**: Launch automated multi-factor scoring and retention predictions.
* **Deliverables**:
  * Build the AI Director orchestrator.
  * Implement the weighted Performance Scoring algorithm.
  * Deploy the Hook & Curiosity loop variations generator.
* **Technical Dependencies**: Phase 1 abstraction interfaces.
* **Success Metric**: AI-selected hooks improve average clip selection alignment with creator selections by 35%.

### Phase 3 — Editing
* **Goal**: Deploy the interactive canvas editor and dynamic planners.
* **Deliverables**:
  * Build the Web Audio timeline canvas with waveform preview.
  * Launch the AI Zoom and B-roll shotlist planner.
  * Create custom styles (Netflix, Apple, Podcast captions).
* **Technical Dependencies**: Phase 2 AI cut sheets.
* **Success Metric**: Reduce average manual clip editing time (trimming/captions) by **at least 40%**.

### Phase 4 — Publishing
* **Goal**: Event-driven scheduling and multi-platform posting.
* **Deliverables**:
  * Build event-driven scheduler.
  * Integrate chunked YouTube/Instagram upload retry policies.
  * Deploy the global Post Status dashboard tab.
* **Technical Dependencies**: Phase 3 completed renders.
* **Success Metric**: Zero missed scheduled uploads and 100% successful recovery on worker interruptions.

### Phase 5 — Learning
* **Goal**: Automatic recommendation refinement based on analytics.
* **Deliverables**:
  * Integrate YouTube Analytics reporting scheduler.
  * Deploy local scoring model retraining module.
* **Technical Dependencies**: Phase 4 social publishing connections.
* **Success Metric**: AI Director suggestions improve view-count performance on scheduled uploads by 20% over 30 days.

---

## 3. Risk & Mitigation Matrix

* **Risk: VRAM Over-Allocation (GPU Out of Memory)**: Local Whisper small model loading alongside browser engines stutters the host machine.
  * *Mitigation*: Enable local CPU execution fallback with maximum 2-thread limits (`torch.set_num_threads(2)`) as the default configuration.
* **Risk: Social Platform API Quota Throttling**: Daily upload limits (e.g. YouTube rolling daily video cap) break scheduled publishing queues.
  * *Mitigation*: Gracefully catch upload limit codes (`uploadLimitExceeded`), mark jobs as `failed-rescheduled` to retry 24 hours later, and display an on-screen warning recommending account verification in YouTube Studio.
