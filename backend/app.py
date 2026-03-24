"""FastAPI backend for microservices release tracking."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from backend.models import get_db, init_db, seed_data
from pathlib import Path

app = FastAPI(title="Microservices Release Tracker")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def startup():
    init_db()
    seed_data()


# --- Services ---

@app.get("/api/services")
def list_services():
    conn = get_db()
    services = conn.execute("SELECT * FROM services ORDER BY name").fetchall()
    conn.close()
    return [dict(s) for s in services]


@app.get("/api/services/{service_id}")
def get_service(service_id: int):
    conn = get_db()
    service = conn.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()
    if not service:
        raise HTTPException(404, "Service not found")
    releases = conn.execute(
        "SELECT * FROM releases WHERE service_id = ? ORDER BY created_at DESC", (service_id,)
    ).fetchall()
    conn.close()
    return {"service": dict(service), "releases": [dict(r) for r in releases]}


# --- Releases ---

@app.get("/api/releases")
def list_releases(environment: Optional[str] = None, status: Optional[str] = None):
    conn = get_db()
    query = """SELECT r.*, s.name as service_name, s.team
               FROM releases r JOIN services s ON r.service_id = s.id"""
    conditions = []
    params = []
    if environment:
        conditions.append("r.environment = ?")
        params.append(environment)
    if status:
        conditions.append("r.status = ?")
        params.append(status)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY r.created_at DESC"
    releases = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in releases]


@app.get("/api/releases/{release_id}")
def get_release(release_id: int):
    conn = get_db()
    release = conn.execute(
        """SELECT r.*, s.name as service_name, s.team
           FROM releases r JOIN services s ON r.service_id = s.id WHERE r.id = ?""",
        (release_id,),
    ).fetchone()
    if not release:
        raise HTTPException(404, "Release not found")
    checklist = conn.execute("SELECT * FROM checklist_items WHERE release_id = ?", (release_id,)).fetchall()
    rollbacks = conn.execute("SELECT * FROM rollbacks WHERE release_id = ?", (release_id,)).fetchall()
    conn.close()
    return {
        "release": dict(release),
        "checklist": [dict(c) for c in checklist],
        "rollbacks": [dict(r) for r in rollbacks],
    }


class ReleaseCreate(BaseModel):
    service_id: int
    version: str
    environment: str
    deployed_by: str
    commit_sha: str = ""
    release_notes: str = ""


@app.post("/api/releases")
def create_release(data: ReleaseCreate):
    conn = get_db()
    cursor = conn.execute(
        """INSERT INTO releases (service_id, version, environment, deployed_by, commit_sha, release_notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (data.service_id, data.version, data.environment, data.deployed_by, data.commit_sha, data.release_notes),
    )
    release_id = cursor.lastrowid
    default_items = [
        "Unit tests passing", "Integration tests passing", "Security scan clean",
        "Performance benchmarks within SLA", "Rollback plan documented",
        "Runbook updated", "Stakeholders notified",
    ]
    for item in default_items:
        conn.execute("INSERT INTO checklist_items (release_id, item) VALUES (?,?)", (release_id, item))
    conn.commit()
    conn.close()
    return {"id": release_id, "status": "created"}


class StatusUpdate(BaseModel):
    status: str


@app.patch("/api/releases/{release_id}/status")
def update_release_status(release_id: int, data: StatusUpdate):
    conn = get_db()
    if data.status == "deployed":
        conn.execute("UPDATE releases SET status = ?, deployed_at = CURRENT_TIMESTAMP WHERE id = ?",
                     (data.status, release_id))
        release = conn.execute("SELECT service_id, version FROM releases WHERE id = ?", (release_id,)).fetchone()
        if release:
            conn.execute("UPDATE services SET current_version = ? WHERE id = ?",
                        (release["version"], release["service_id"]))
    else:
        conn.execute("UPDATE releases SET status = ? WHERE id = ?", (data.status, release_id))
    conn.commit()
    conn.close()
    return {"status": "updated"}


# --- Dashboard Stats ---

@app.get("/api/stats")
def get_stats():
    conn = get_db()
    total_services = conn.execute("SELECT COUNT(*) FROM services").fetchone()[0]
    healthy = conn.execute("SELECT COUNT(*) FROM services WHERE status = 'healthy'").fetchone()[0]
    total_releases = conn.execute("SELECT COUNT(*) FROM releases").fetchone()[0]
    deployed = conn.execute("SELECT COUNT(*) FROM releases WHERE status = 'deployed'").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM releases WHERE status IN ('pending', 'in_progress')").fetchone()[0]
    rollbacks = conn.execute("SELECT COUNT(*) FROM rollbacks").fetchone()[0]

    recent = conn.execute(
        """SELECT r.*, s.name as service_name FROM releases r
           JOIN services s ON r.service_id = s.id ORDER BY r.created_at DESC LIMIT 5"""
    ).fetchall()

    by_team = conn.execute(
        "SELECT team, COUNT(*) as count FROM services GROUP BY team ORDER BY count DESC"
    ).fetchall()

    conn.close()
    return {
        "total_services": total_services,
        "healthy_services": healthy,
        "total_releases": total_releases,
        "deployed_releases": deployed,
        "pending_releases": pending,
        "rollback_count": rollbacks,
        "recent_releases": [dict(r) for r in recent],
        "services_by_team": [dict(t) for t in by_team],
    }


# Serve frontend
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

    @app.get("/app")
    def serve_frontend():
        return FileResponse(str(frontend_path / "index.html"))
