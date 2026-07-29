# 06 - Deployment Strategies: Local Desktop & AWS Cloud

ScrollStop AI is designed to scale from a single-user local studio app into a multi-tenant cloud application.

---

## 1. Local Studio Desktop Deployment

For individual creators, the app runs entirely on the host machine:

### System Requirements
* **OS**: macOS 13+, Windows 10+, Linux.
* **Memory**: 16 GB unified RAM recommended for running Whisper small model.
* **Prerequisites**: FFmpeg, Node.js 18, Python 3.10.

### Execution Process
* The unified bash script `./run.sh` bootstraps the local python virtual environment, installs PIP packages, runs frontend Next.js development server on port 3000, and binds FastAPI on port 8000.
* **Storage**: Local filesystem directories under `~/Movies/ScrollStopAI/` hold raw videos, transcripts, rendered clips, and thumbnails.
* **Database**: Local SQLite binary `scrollstop.db` stores app data.

---

## 2. Enterprise AWS Cloud Deployment

To scale the platform to teams, marketing agencies, and commercial SaaS deployment, we transition to an AWS containerized architecture:

```
┌──────────────────────────────────────────────────────────┐
│                    Route 53 DNS                          │
└──────────────────────────┬───────────────────────────────┘
                           ▼
              Application Load Balancer (ALB)
        ┌──────────────────┴──────────────────┐
        ▼                                     ▼
┌──────────────┐                       ┌──────────────┐
│ ECS Frontend │                       │ ECS Backend  │
│ (Next.js)    │                       │ (FastAPI)    │
└──────────────┘                       └──────┬───────┘
                                              │
                                              ├─> SQS (Job Queue)
                                              │    │
                                              │    ▼
                                              │  ECS Celery Workers
                                              │  (Whisper/FFmpeg Nodes)
                                              │
                                              ├─> RDS Postgres + pgvector
                                              │
                                              └─> S3 Bucket (Media Store)
```

### Infrastructure Components

#### A. Elastic Container Service (ECS) & AWS Fargate
* **Next.js Frontend Container**: Deployed on ECS Fargate behind an Application Load Balancer (ALB).
* **FastAPI Backend Container**: Handles API routing, user management, and workspace database records.
* **Celery GPU Workers**: Scaled on ECS EC2 instances equipped with NVIDIA CUDA GPU drivers (`g5.xlarge` or similar) to handle multi-threaded Whisper transcription, scene detection, and FFmpeg renders.

#### B. Storage & Cloud Databases
* **Amazon S3**: Centralized object storage holding raw source podcasts, asset profiles (logos, sound files), and rendered exports. S3 presigned URLs are generated for secure frontend clip preview playback.
* **Amazon RDS PostgreSQL + pgvector**: Replaces SQLite. Custom columns store text-embedding vectors to support semantic clip search features at scale.

#### C. Async Job Brokerage
* **Amazon SQS / Redis**: Manages the message broker queue. FastAPI posts tasks (transcription, rendering) to SQS, which celery workers pick up asynchronously, updating database job records.
