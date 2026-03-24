# Microservices Release Tracker

A full-stack release management system for tracking deployments across microservices. Provides version tracking, deployment status, release readiness checklists, rollback history, and a real-time dashboard.

## Problem Statement

Organizations running dozens of microservices need centralized visibility into what's deployed where, what's pending, and what's been rolled back. TPMs coordinating releases across teams need a single source of truth for release status, readiness gates, and deployment history.

## Features

- **Service Registry** — Track all microservices with team ownership, language, and health status
- **Release Management** — Create, deploy, and track releases across staging and production
- **Release Readiness Checklists** — Default checklist items (tests, security scan, runbook) for every release
- **Rollback Tracking** — Full rollback history with reasons and rollback targets
- **Dashboard** — Real-time KPIs, recent releases, and service health grid
- **REST API** — Full CRUD API for integration with CI/CD pipelines
- **Docker Support** — Docker Compose for easy local deployment

## Architecture

```mermaid
graph TD
    A[Frontend - HTML/JS] --> B[FastAPI Backend]
    B --> C[SQLite Database]
    B --> D[Service Registry]
    B --> E[Release Manager]
    B --> F[Checklist Engine]
    B --> G[Rollback Tracker]
    H[CI/CD Pipeline] --> B
    I[Docker Compose] --> A
    I --> B
```

## Release Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending: Release Created
    Pending --> InProgress: Deploy Started
    InProgress --> Deployed: Deploy Success
    InProgress --> Failed: Deploy Failed
    Deployed --> RolledBack: Rollback Initiated
    Failed --> [*]
    RolledBack --> [*]
    Deployed --> [*]
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | FastAPI (Python) |
| Database | SQLite |
| Frontend | Vanilla HTML/CSS/JS |
| Containerization | Docker, Docker Compose |
| API Docs | Auto-generated (FastAPI /docs) |

## Setup

```bash
# Clone the repository
git clone https://github.com/kgautam28/microservices-release-tracker.git
cd microservices-release-tracker

# Option 1: Run directly
pip install -r requirements.txt
python run.py
# API at http://localhost:8000/docs, Dashboard at http://localhost:8000/app

# Option 2: Docker Compose
docker-compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/services` | List all services |
| GET | `/api/services/{id}` | Service details with releases |
| GET | `/api/releases` | List releases (filter by env/status) |
| GET | `/api/releases/{id}` | Release detail with checklist |
| POST | `/api/releases` | Create new release |
| PATCH | `/api/releases/{id}/status` | Update release status |
| GET | `/api/stats` | Dashboard statistics |

## Project Structure

```
microservices-release-tracker/
├── run.py                      # Application entry point
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── backend/
│   ├── __init__.py
│   ├── app.py                  # FastAPI routes and middleware
│   └── models.py               # Database schema and seed data
└── frontend/
    └── index.html              # Dashboard UI
```

## Author

**Gautam Katta** — Technical Program Manager
