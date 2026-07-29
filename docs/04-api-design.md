# 04 - API Specification: OpenAPI Endpoints

The ScrollStop API is built with FastAPI. It exposes JSON endpoints for frontend orchestration and background workers.

---

## 1. Projects & Ingestion

### `POST /api/projects` (Create Ingestion Job)
* **Description**: Create a project and queue background downloads/audio extractions.
* **Request Body**:
  ```json
  {
    "name": "My Podcast",
    "source_type": "youtube",
    "source_path_or_url": "https://youtu.be/...",
    "campaign_id": 1
  }
  ```
* **Response (202 Accepted)**:
  ```json
  {
    "project_id": 14,
    "status": "pending",
    "message": "Ingest job queued successfully."
  }
  ```

---

## 2. Clips & Versioning Control

### `GET /api/projects/{id}/clips` (Fetch Clip Candidates)
* **Description**: Returns all clips identified and scored by the AI Director.
* **Response (200 OK)**:
  ```json
  [
    {
      "id": 23,
      "project_id": 14,
      "start_time": 124.5,
      "end_time": 165.0,
      "duration": 40.5,
      "performance_prediction": {
        "score": 94,
        "retention_rate_pct": 91,
        "completion_rate_pct": 88,
        "signals": {
          "hook_quality": 96,
          "visual_dynamics": 89
        }
      },
      "active_version": 2
    }
  ]
  ```

### `POST /api/clips/{id}/versions` (Save Edit Variant)
* **Description**: Saves a new user-edited version on the timeline.
* **Request Body**:
  ```json
  {
    "edit_xml": "<timeline><cuts>...</cuts></timeline>"
  }
  ```
* **Response (201 Created)**:
  ```json
  {
    "version_id": 105,
    "version_number": 3,
    "status": "draft"
  }
  ```

---

## 3. Publishing & Queue Monitoring

### `GET /api/publish-jobs` (Global Queue Monitor)
* **Description**: Fetch scheduled, executing, and historical post uploads.
* **Response (200 OK)**:
  ```json
  [
    {
      "id": 12,
      "clip_id": 14,
      "channel_name": "Tech Shorts",
      "platform": "youtube",
      "status": "published",
      "published_time": "2026-07-14T02:40:00Z",
      "platform_post_url": "https://www.youtube.com/shorts/wpmrJ2ablbY",
      "metrics": {
        "views": 10420,
        "likes": 540,
        "comments": 22
      }
    }
  ]
  ```

---

## 4. Operational Telemetry & Analytics

### `GET /api/analytics/operational`
* **Description**: Queries computational benchmarks and cost dashboards.
* **Response (200 OK)**:
  ```json
  {
    "total_videos_processed": 14,
    "total_hours_ingested": 28.5,
    "average_render_time_sec": 124.0,
    "total_openai_tokens": 124000,
    "total_gemini_tokens": 580000,
    "accumulated_api_cost_usd": 12.45,
    "current_cpu_load_pct": 24.5,
    "current_gpu_load_pct": 0.0
  }
  ```
