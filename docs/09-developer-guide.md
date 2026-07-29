# 09 - Developer Guide: Enterprise Setup & Project Structure

This guide provides developers with the setup instructions and directory layout conventions required to contribute to ScrollStop AI.

---

## 1. Directory Tree Layout

```
scrollstop-ai/
├── docs/                 # System Architecture & Design Documents
├── frontend/             # Next.js Frontend Application
│   ├── public/           # Static Icons, SVG Assets
│   └── src/
│       └── app/          # App router pages (settings, posts, campaigns)
└── backend/              # FastAPI Application
    ├── app/
    │   ├── database.py   # SQLAlchemy Connection Config
    │   ├── main.py       # API Entrypoint
    │   ├── models.py     # Database schema tables
    │   ├── schemas.py    # Pydantic serialization models
    │   ├── services/     # Abstract Providers & Core Logic
    │   │   ├── core/     # Job Queue & Event Bus Core
    │   │   ├── edit/     # Timeline & Video Rendering Engine
    │   │   ├── intel/    # AI Director & Performance Scoring Agents
    │   │   └── pub/      # Social Post Schedulers & APIs
    │   └── utils/        # Global helpers
    ├── tests/            # Pytest suite
    ├── run.sh            # Local unified startup script
    └── requirements.txt  # Python PIP dependencies
```

---

## 2. Setting Up Your Development Environment

### Local Ingestion Setup
1. Clone the repository and navigate into it:
   ```bash
   git clone https://github.com/Anuj55112/vidoe_clipper.git
   cd vidoe_clipper
   ```
2. Initialize dependencies and launch servers:
   ```bash
   ./run.sh
   ```

### Database Migration Process
* To add columns or database updates, navigate to `backend` and use `alembic` to generate schemas migrations:
  ```bash
  cd backend
  source venv/bin/activate
  alembic revision --autogenerate -m "add_operational_logs_table"
  alembic upgrade head
  ```

### Executing Tests
1. Python unit tests:
   ```bash
   cd backend
   venv/bin/pytest
   ```
2. Playwright E2E tests:
   ```bash
   cd frontend
   npx playwright test
   ```
