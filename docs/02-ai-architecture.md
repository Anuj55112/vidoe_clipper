# 02 - AI Agent Architecture & Performance Prediction

ScrollStop AI replaces monolithic scripts with a highly structured orchestrator (the **AI Director**) coordinating specialized, modular **AI Agents**.

---

## 1. The AI Director Orchestrator

The **AI Director** acts as the central router and planner of the intelligence layer. It analyzes the raw content source and delegates structured work to dedicated agents.

```
                  ┌─────────────────────┐
                  │     AI Director     │
                  └──────────┬──────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Transcript  │     │  Hook Agent │     │ Editing     │
  │ Agent       │     │             │     │ Agent       │
  └─────────────┘     └─────────────┘     └─────────────┘
```

### Core Responsibilities
1. Parse the video transcript chunks.
2. Direct the **Transcript Agent** to generate time-coded speech segments.
3. Direct the **Hook Agent** to identify opening options.
4. Direct the **Editing Agent** to lay out B-roll cards and dynamic crop locations.
5. Generate social metadata, hashtags, and description recommendations.

---

## 2. Specialized Modular Agents

Each AI operation is managed by a dedicated agent implementing a standard interface:

```python
class BaseAgent(ABC):
    @abstractmethod
    def execute(self, payload: Dict[str, Any]) -> AgentResult:
        """Executes the agent's core task with logging, monitoring, and validation."""
        pass
```

### The Agent Registry

#### A. Transcript Agent
* **Responsibilities**: Generate speech text and synchronize word-level start/end timestamps.
* **Inputs**: WAV audio track path, language code.
* **Outputs**: JSON file containing list of words with precise timestamps (`start`, `end`, `word`).
* **Retry Strategy**: Fallback to CPU-based Whisper if GPU runs out of VRAM; chunk audio if file exceeds size limits.

#### B. Hook Agent
* **Responsibilities**: Identify high-impact opening statements (0–3 seconds) and construct title variations.
* **Inputs**: Completed transcript JSON.
* **Outputs**: List of hook options with curiosity angles and confidence ratings.

#### C. Editing Agent (Cuts & Zooms)
* **Responsibilities**: Suggest timeline markers, camera zoom actions, B-roll placement tags, and dynamic reframing actions.
* **Inputs**: Enhanced transcript, scene detection boundaries.
* **Outputs**: Suggested edit list (XML-based cut sheet).

#### D. Caption Agent
* **Responsibilities**: Align transcript words into visual line groups, identify keywords, and select highlight colors.
* **Inputs**: Timed transcript, brand presets.
* **Outputs**: Configured ASS style subtitle file.

#### E. Publishing Agent
* **Responsibilities**: Schedule publishing slots, execute OAuth authentication, and upload raw MP4s.
* **Inputs**: Rendered video path, channel credentials, scheduled post time.
* **Outputs**: Platform post ID, target URL.

---

## 3. Multi-Factor Content Performance Scoring Engine

Instead of subjective virality indicators, the platform uses a multi-factor mathematical scoring model:

$$\text{Performance Score} = \sum (S_i \times W_i)$$

Where $S_i$ represents individual signal scores, and $W_i$ represents their specific weights:

| Signal Name | Weight | Evaluation Criteria |
|---|---|---|
| **Hook Quality** | 25% | First 3 seconds curiosity gap and opening emotion. |
| **Story Structure** | 15% | Narrative progression, setup, and climax definition. |
| **Emotional Intensity** | 15% | Vocal tone changes and dramatic expressions. |
| **Curiosity Gap** | 15% | Delayed reveal metrics throughout the video body. |
| **Visual Dynamics** | 10% | Scene change frequency (every 2-4 seconds). |
| **Speech Pace** | 10% | Cadence velocity (words per minute). |
| **Topic Momentum** | 10% | Comparison against real-time search trends. |

### Prediction Metric Definitions
* **Retention Probability (%)**: Predicted fraction of viewers still watching at the 10-second mark.
* **Completion Rate (%)**: Estimated percentage of viewers watching until the final second.
* **Viewer Satisfaction**: Probabilistic score indicating like/comment engagement ratios.
