# 03 - Database Design: Versioning & Asset Management

ScrollStop AI uses a relational database schema (SQLite locally, migratable to PostgreSQL pgvector) designed for backward compatibility and tracking version histories, assets, and operational logs.

---

## 1. Entity Relationship Diagram (ERD)

```
┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│     Campaign     │ 1   * │     Project      │ 1   * │    QueueItem     │
│ (brief, tags)    ├──────>│ (source, paths)  ├──────>│ (job_state, log) │
└──────────────────┘       └────────┬─────────┘       └──────────────────┘
                                    │ 1
                                    │
                                    ▼ *
                           ┌──────────────────┐       ┌──────────────────┐
                           │       Clip       │ 1   * │   ClipVersion    │
                           │ (times, status)  ├──────>│ (xml_cuts, path) │
                           └────────┬─────────┘       └──────────────────┘
                                    │ 1
                                    │
                                    ▼ *
                           ┌──────────────────┐       ┌──────────────────┐
                           │    PublishJob    │ *   1 │     Channel      │
                           │ (sched, stats)   │<──────┤ (platform, token)│
                           └──────────────────┘       └──────────────────┘
```

---

## 2. Revised Table Schemas

### `settings` (System Configuration)
* `key` (String, Primary Key): Configuration key (e.g. `openai_api_key`).
* `value` (String): Stored value.

### `assets` (Central Asset Management)
* `id` (Integer, Primary Key): Unique identifier.
* `asset_type` (String): `'logo'`, `'font'`, `'music'`, `'outro'`, `'intro'`, `'preset'`.
* `name` (String): Friendly name (e.g. "Brand Outro").
* `file_path` (String): Absolute path to the physical asset file.
* `metadata_json` (Text): Extended tags, font weight mappings, or music bpm parameters.

### `clips` (Clip Headers)
* `id` (Integer, Primary Key): Unique identifier.
* `project_id` (Integer, Foreign Key): Reference to owner project.
* `title` (String): Base title.
* `start_time` (Float): Initial crop start time.
* `end_time` (Float): Initial crop end time.
* `current_version_id` (Integer, Nullable): Pointer to active version in `clip_versions`.

### `clip_versions` (Version History & Rollbacks)
* `id` (Integer, Primary Key): Unique identifier.
* `clip_id` (Integer, Foreign Key): Reference to parent clip.
* `version_number` (Integer): Incremental version index (e.g. 1, 2, 3).
* `edit_xml` (Text): The XML sequence document detailing cuts, zooms, and B-roll inserts.
* `video_path` (String): Path to the rendered MP4 file for this specific version.
* `thumbnail_path` (String): Path to the rendered thumbnail file.
* `created_at` (DateTime): Timestamp of edit save.

### `channels` (Social Accounts)
* `id` (Integer, Primary Key): Unique identifier.
* `platform` (String): `'instagram'`, `'youtube'`.
* `name` (String): User-friendly channel handle.
* `credentials_json` (Text): Secure local storage of OAuth client secrets and refresh tokens.

### `publish_jobs` (Scheduled Uploads & Performance Logs)
* `id` (Integer, Primary Key): Unique identifier.
* `clip_id` (Integer, Foreign Key): Reference to source clip.
* `channel_id` (Integer, Foreign Key): Target upload account.
* `status` (String): `'draft'`, `'scheduled'`, `'queued'`, `'publishing'`, `'published'`, `'failed'`.
* `scheduled_time` (DateTime): Post date.
* `published_time` (DateTime): Actual publication date.
* `platform_post_url` (String): Link to watch.
* `views` (Integer): Operational performance logs count.
* `likes` (Integer)
* `comments` (Integer)

### `operational_logs` (Observability & Telemetry)
* `id` (Integer, Primary Key): Unique identifier.
* `job_id` (Integer, Nullable): Reference to queue job.
* `operation_name` (String): E.g., `'whisper_transcription'`, `'ffmpeg_render'`.
* `duration_ms` (Integer): Action latency.
* `cpu_usage_pct` (Float): Host processor utilization load.
* `gpu_usage_pct` (Float): Host GPU utilization load.
* `tokens_consumed` (Integer): OpenAI/Gemini token counts.
* `status` (String): `'success'`, `'failed'`.
