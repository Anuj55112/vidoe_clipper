# 01 - System Architecture: The Layered Content OS

ScrollStop AI is structured as a decoupled, layered local client-server application. It separates intelligence gathering, editing execution, file storage, and social media dissemination into clean modules.

---

## 1. The Four Product Layers

The entire platform is organized around four architectural layers:

```
┌────────────────────────────────────────────────────────┐
│               LAYER 1 — AI INTELLIGENCE                │
│ (Performance Scorer, Hook Gen, Curiosity Loop, Trends) │
└───────────────────────────┬────────────────────────────┘
                            │ (JSON Recommendations)
┌───────────────────────────▼────────────────────────────┐
│            LAYER 2 — CREATIVE EDITING ENGINE           │
│ (Timeline, Subtitles, B-roll Planner, Renderer)        │
└───────────────────────────┬────────────────────────────┘
                            │ (MP4 Assets / XML Cuts)
┌───────────────────────────▼────────────────────────────┐
│          LAYER 3 — PUBLISHING & DISTRIBUTION           │
│ (Batch Ingestion, Scheduler, Platform Publisher)       │
└───────────────────────────┬────────────────────────────┘
                            │ (API Status / Metrics)
┌───────────────────────────▼────────────────────────────┐
│         LAYER 4 — KNOWLEDGE & CONTENT LIBRARY          │
│ (Vector Store, Semantic Library, Speaker & Presets)    │
└────────────────────────────────────────────────────────┘
```

### Layer 1 — AI Intelligence
This layer is purely analytical. It parses transcripts and visual signals, scoring content and planning recommendations. **It never modifies media directly.**
* **Content Performance Prediction**: Scoring clips on retention, completion rates, and platform matches.
* **Hook Generator**: Suggesting punchy variants for opening segments.
* **Curiosity Loop Planner**: Designing reveal schedules to improve retention.
* **Trend & Pattern Library**: Matching segments against trending topics and proven viral structures.
* **Attention Heatmap**: Tracking scene and vocal energy profiles to spot boring segments.

### Layer 2 — Creative Editing Engine
This layer converts the recommendations from Layer 1 into physical files.
* **Timeline Canvas**: Synchronizing tracks, text, waveform audio, and B-roll.
* **Subtitler & Caption Engine**: Rendering ASS animated overlays (Hormozi, MrBeast, Minimal).
* **AI Zoom & B-roll Planners**: Directing camera punch-ins, reframes, and stock media placements.
* **FFmpeg Export Pipeline**: Stitching assets, overlaying audio shifts, and rendering final MP4 clips.

### Layer 3 — Publishing & Distribution
This layer manages channel routing, schedules, and analytics retrieval.
* **Social Post Scheduler**: Managing custom posting intervals and calendars.
* **Platform Publisher**: Executing OAuth sessions and chunked uploads to YouTube and Instagram APIs.
* **Publishing Telemetry**: Gathering view counts, likes, and retention metrics.

### Layer 4 — Knowledge & Content Library
The archival layer hosting resources and semantic search profiles.
* **Vector Store**: Managing paragraph-level embeddings of all processed transcripts.
* **Semantic search**: Querying historical databases by concept or emotion.
* **Asset Library**: Centralized storage for reusable assets (fonts, brand logos, music).

---

## 2. Decoupled Event-Driven Flow

All modules communicate asynchronously via a local Event Bus. This ensures that heavy processing jobs do not block user interactions.

```mermaid
sequenceDiagram
    participant User as Next.js Dashboard
    participant API as FastAPI Gateway
    participant Bus as Event Bus
    participant Ingest as Ingestion Worker
    participant AI as AI Director Agent
    participant Render as Editing Worker
    
    User->>API: Import Video URL
    API->>Bus: Publish event: "video.imported"
    Bus->>Ingest: Trigger download and WAV extraction
    Ingest->>Bus: Publish event: "audio.extracted"
    Bus->>AI: Trigger Whisper transcription & analysis
    AI->>Bus: Publish event: "analysis.completed"
    Bus->>User: Update Dashboard: "Clips Recommended (Awaiting Review)"
    User->>API: Approve Hook & Cuts
    API->>Bus: Publish event: "clip.approved"
    Bus->>Render: Trigger FFmpeg render queue
    Render->>Bus: Publish event: "clip.rendered"
```

---

## 3. Internal Job Queue Layout

Every background task is executed as an isolated **Job** with progress tracking, state management, and retry capabilities.

* **Job Entity Schema**:
  * `id`: Unique UUID.
  * `job_type`: `'import'`, `'transcribe'`, `'analyze'`, `'render'`, `'publish'`.
  * `status`: `'pending'`, `'running'`, `'completed'`, `'failed'`.
  * `payload`: JSON object containing arguments (e.g. video paths, times).
  * `progress`: Float value (0.0 to 100.0).
  * `retry_count`: Current retry attempt.
  * `error_log`: Details of execution failures.
