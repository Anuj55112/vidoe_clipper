# 07 - Testing Strategy: Unit, Integration & E2E

ScrollStop AI implements a multi-tier testing framework to ensure code changes, formatting render scripts, and AI agent recommendations are fully validated.

---

## 1. Unit Testing Strategy

Unit tests are written with `pytest` and target individual classes in isolation, utilizing mock drivers for external providers.

### A. AI Provider Mocking
To prevent API cost drainage and network dependencies during local test sweeps, we mock the `LLMProvider` and `TranscriberProvider`:
```python
def test_llm_analyzer_with_mock():
    # Setup mock LLM return payload matching the clips schema
    mock_llm = MockLLMProvider(return_value={
        "clips": [{
            "start_time": 10.0,
            "end_time": 25.0,
            "title": "Mock Hook Clip",
            "hook_score": 90
        }]
    })
    
    # Run analyzer
    clips = LLMAnalyzer.analyze_transcript(sample_transcript, mock_llm)
    assert len(clips) == 1
    assert clips[0]["title"] == "Mock Hook Clip"
```

### B. Core Services Validation
* **Audio Extraction**: Verifies FFmpeg generates 16kHz WAV outputs.
* **Caption Style Mapping**: Tests that ASS converters inject correct color tags, font sizes, and styles matching Alex Hormozi/MrBeast parameters.

---

## 2. Integration Testing Strategy

Integration tests verify data transitions across database entities and background workers.

* **DB Transaction Tests**: Asserts that project state transitions (`pending` -> `processing` -> `completed`) write correctly to database models, even on transaction rollbacks.
* **Local Whisper Execution**: Tests local Whisper transcription outputs with mock audio inputs. Asserts word boundaries are successfully returned.

---

## 3. End-to-End (E2E) Test Suite

E2E testing is conducted using **Playwright** on the Next.js frontend app.

* **Key Flows Validated**:
  1. **Timeline Cuts**: Simulates drag-and-drop modifications on the timeline canvas. Asserts that backend API calls successfully write new version items (`clip_versions`).
  2. **Campaign Brief Matching**: Validates the upload of a campaign document, trigger analysis, and check warning overlay banners on the dashboard.
  3. **Social Publishing Check**: Asserts that scheduled posts display the correct platform target icon, post time, and retry buttons on the Post Status page.
