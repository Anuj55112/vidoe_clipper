# ADR-003: Abstracting Speech-to-Text & Video Rendering Engines

## Status
Approved

## Context
ScrollStop AI handles speech-to-text transcription and video rendering/subtitle generation. We need to decide how these core engines are integrated.

## Decision
We abstract the transcription and rendering libraries behind adapter interfaces:
1. **TranscriberProvider**: Abstracts Whisper local (default), Deepgram API, and AssemblyAI.
2. **VideoRenderer**: Abstracts FFmpeg CLI executions, ensuring we can transition to cloud rendering platforms (like Remotion or CapCut API) in the future.

## Consequences
* **Pros**:
  * Prevents hardcoding system execution calls.
  * Facilitates scaling the video render workload across server nodes in cloud deployments.
* **Cons**:
  * Timeline edit sheet schemas must be carefully standardized (using XML or JSON cut profiles) to ensure all rendering providers interpret edit lists identically.
