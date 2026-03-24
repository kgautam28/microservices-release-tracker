"""Database models for release tracking."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "releases.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            team TEXT NOT NULL,
            repo_url TEXT,
            language TEXT,
            current_version TEXT DEFAULT '0.0.0',
            status TEXT DEFAULT 'healthy'
                CHECK(status IN ('healthy', 'degraded', 'down', 'deploying'))
        );

        CREATE TABLE IF NOT EXISTS releases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id INTEGER NOT NULL,
            version TEXT NOT NULL,
            environment TEXT NOT NULL CHECK(environment IN ('staging', 'production')),
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending', 'in_progress', 'deployed', 'rolled_back', 'failed')),
            deployed_by TEXT,
            commit_sha TEXT,
            release_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            deployed_at TIMESTAMP,
            FOREIGN KEY (service_id) REFERENCES services(id)
        );

        CREATE TABLE IF NOT EXISTS checklist_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            release_id INTEGER NOT NULL,
            item TEXT NOT NULL,
            checked INTEGER DEFAULT 0,
            checked_by TEXT,
            FOREIGN KEY (release_id) REFERENCES releases(id)
        );

        CREATE TABLE IF NOT EXISTS rollbacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            release_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            rolled_back_to TEXT NOT NULL,
            rolled_back_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (release_id) REFERENCES releases(id)
        );
    """)
    conn.commit()
    conn.close()


def seed_data():
    conn = get_db()
    if conn.execute("SELECT COUNT(*) FROM services").fetchone()[0] > 0:
        conn.close()
        return

    services = [
        ("auth-service", "Identity", "https://github.com/org/auth-service", "Go", "2.4.1", "healthy"),
        ("payment-api", "Payments", "https://github.com/org/payment-api", "Java", "3.1.0", "healthy"),
        ("user-service", "Backend", "https://github.com/org/user-service", "Python", "1.8.2", "healthy"),
        ("notification-service", "Backend", "https://github.com/org/notification-service", "Python", "1.3.5", "degraded"),
        ("search-api", "Search", "https://github.com/org/search-api", "Rust", "0.9.1", "healthy"),
        ("api-gateway", "Platform", "https://github.com/org/api-gateway", "Go", "4.2.0", "healthy"),
        ("frontend-web", "Frontend", "https://github.com/org/frontend-web", "TypeScript", "5.12.0", "healthy"),
        ("mobile-bff", "Mobile", "https://github.com/org/mobile-bff", "Node.js", "2.1.3", "healthy"),
        ("analytics-pipeline", "Data", "https://github.com/org/analytics-pipeline", "Python", "1.0.4", "deploying"),
        ("config-service", "Platform", "https://github.com/org/config-service", "Go", "1.5.0", "healthy"),
    ]

    for s in services:
        conn.execute("INSERT INTO services (name, team, repo_url, language, current_version, status) VALUES (?,?,?,?,?,?)", s)

    releases = [
        (1, "2.4.1", "production", "deployed", "Alice Chen", "abc1234", "OAuth2 PKCE flow support", "2024-05-10 09:00:00", "2024-05-10 09:15:00"),
        (1, "2.4.0", "production", "deployed", "Alice Chen", "def5678", "Token refresh improvements", "2024-04-28 10:00:00", "2024-04-28 10:20:00"),
        (2, "3.1.0", "production", "deployed", "Bob Martinez", "ghi9012", "Stripe API v3 migration", "2024-05-08 14:00:00", "2024-05-08 14:30:00"),
        (2, "3.0.1", "production", "rolled_back", "Bob Martinez", "jkl3456", "Hotfix: decimal precision in totals", "2024-05-01 16:00:00", "2024-05-01 16:10:00"),
        (3, "1.8.2", "production", "deployed", "Carol Park", "mno7890", "Profile photo upload endpoint", "2024-05-12 11:00:00", "2024-05-12 11:25:00"),
        (4, "1.3.5", "staging", "in_progress", "Dan Kim", "pqr1234", "Fix memory leak in WebSocket handler", "2024-05-14 08:00:00", None),
        (5, "0.9.1", "production", "deployed", "Eva Johnson", "stu5678", "Elasticsearch 8 upgrade", "2024-05-06 13:00:00", "2024-05-06 13:45:00"),
        (6, "4.2.0", "production", "deployed", "Frank Lee", "vwx9012", "Rate limiting per API key tier", "2024-05-09 10:00:00", "2024-05-09 10:20:00"),
        (7, "5.12.0", "production", "deployed", "Grace Wu", "yza3456", "Dashboard redesign launch", "2024-05-11 15:00:00", "2024-05-11 15:10:00"),
        (9, "1.0.4", "staging", "pending", "Raj Patel", "bcd7890", "Kafka consumer group rebalancing fix", "2024-05-14 09:00:00", None),
    ]

    for r in releases:
        conn.execute("""INSERT INTO releases (service_id, version, environment, status, deployed_by,
                       commit_sha, release_notes, created_at, deployed_at) VALUES (?,?,?,?,?,?,?,?,?)""", r)

    default_checklist = [
        "Unit tests passing",
        "Integration tests passing",
        "Security scan clean",
        "Performance benchmarks within SLA",
        "Rollback plan documented",
        "Runbook updated",
        "Stakeholders notified",
    ]

    for release_id in range(1, 11):
        for item in default_checklist:
            checked = 1 if release_id <= 9 else 0
            conn.execute("INSERT INTO checklist_items (release_id, item, checked) VALUES (?,?,?)",
                        (release_id, item, checked))

    conn.execute("INSERT INTO rollbacks (release_id, reason, rolled_back_to, rolled_back_by) VALUES (?,?,?,?)",
                (4, "Decimal precision bug caused incorrect payment totals", "3.0.0", "Bob Martinez"))

    conn.commit()
    conn.close()
