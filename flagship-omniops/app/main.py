from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_FILE = BASE_DIR / "dashboard.html"
STATUSES = ("new", "contacted", "qualified", "won", "lost")
CHANNELS = ("website", "whatsapp", "email", "voice", "manual")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def database_path() -> str:
    return os.getenv("OMNIOPS_DATABASE_PATH", "./data/omniops.db")


def connect_db() -> sqlite3.Connection:
    path = Path(database_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def init_db() -> None:
    with connect_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                payload_fingerprint TEXT NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                channel TEXT NOT NULL,
                message TEXT NOT NULL,
                priority TEXT NOT NULL,
                score INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (lead_id) REFERENCES leads(id)
            );

            CREATE INDEX IF NOT EXISTS idx_leads_created_at ON leads(created_at);
            CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status);
            CREATE INDEX IF NOT EXISTS idx_audit_lead_id ON audit_events(lead_id);
            """
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="OmniOps — OmniEngine AI Studio",
    description="AI-ready lead operations reference API with idempotency, audit events, and human oversight.",
    version="1.0.0",
    lifespan=lifespan,
)


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    expected = os.getenv("OMNIOPS_API_KEY", "dev-only-change-me")
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


class LeadCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=2, max_length=100)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=32)
    channel: Literal["website", "whatsapp", "email", "voice", "manual"]
    message: str = Field(min_length=5, max_length=4000)
    contact_consent: bool

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().lower()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("email must be a valid email address")
        return value

    @field_validator("phone")
    @classmethod
    def normalise_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+")
        if len(cleaned) < 7 or len(cleaned) > 16:
            raise ValueError("phone must contain 7 to 16 digits, optionally prefixed by +")
        return cleaned

    @field_validator("contact_consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("contact_consent must be true before creating a contactable lead")
        return value


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["new", "contacted", "qualified", "won", "lost"]


def classify_lead(message: str) -> tuple[str, int]:
    """Transparent baseline rules; this is not an LLM or trained model."""
    text = message.casefold()
    score = 20
    if any(term in text for term in ("urgent", "today", "asap", "this week", "immediately")):
        score += 30
    if any(term in text for term in ("price", "budget", "quote", "cost", "₹", "inr")):
        score += 20
    if any(term in text for term in ("book", "appointment", "site visit", "schedule", "demo")):
        score += 20
    if any(term in text for term in ("just browsing", "not sure", "maybe later")):
        score -= 10
    score = max(0, min(score, 100))
    priority = "high" if score >= 70 else "medium" if score >= 40 else "low"
    return priority, score


def lead_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "channel": row["channel"],
        "message": row["message"],
        "priority": row["priority"],
        "score": row["score"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(DASHBOARD_FILE)


@app.get("/health")
def health():
    return {"status": "ok", "service": "omniops", "time": now_iso()}


@app.post("/api/v1/leads", dependencies=[Depends(require_api_key)])
def create_lead(
    payload: LeadCreate,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=128),
):
    normalised = payload.model_dump()
    fingerprint = hashlib.sha256(
        json.dumps(normalised, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    priority, score = classify_lead(payload.message)
    timestamp = now_iso()
    lead_id = str(uuid.uuid4())

    with connect_db() as db:
        existing = db.execute(
            "SELECT * FROM leads WHERE idempotency_key = ?", (idempotency_key,)
        ).fetchone()
        if existing:
            if existing["payload_fingerprint"] != fingerprint:
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency-Key was already used with a different request payload",
                )
            return {"lead": lead_dict(existing), "duplicate": True}

        try:
            db.execute(
                """
                INSERT INTO leads (
                    id, idempotency_key, payload_fingerprint, name, email, phone,
                    channel, message, priority, score, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?)
                """,
                (
                    lead_id,
                    idempotency_key,
                    fingerprint,
                    payload.name,
                    payload.email,
                    payload.phone,
                    payload.channel,
                    payload.message,
                    priority,
                    score,
                    timestamp,
                    timestamp,
                ),
            )
            db.execute(
                "INSERT INTO audit_events (lead_id, event_type, details, created_at) VALUES (?, ?, ?, ?)",
                (lead_id, "lead.created", json.dumps({"channel": payload.channel, "priority": priority}), timestamp),
            )
        except sqlite3.IntegrityError:
            # A concurrent request may have inserted the same idempotency key.
            existing = db.execute(
                "SELECT * FROM leads WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if existing and existing["payload_fingerprint"] == fingerprint:
                return {"lead": lead_dict(existing), "duplicate": True}
            raise HTTPException(status_code=409, detail="Conflicting idempotency key")

        row = db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        return {"lead": lead_dict(row), "duplicate": False}


@app.get("/api/v1/leads", dependencies=[Depends(require_api_key)])
def list_leads(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
):
    if status and status not in STATUSES:
        raise HTTPException(status_code=422, detail="Unsupported status")
    with connect_db() as db:
        if status:
            rows = db.execute(
                "SELECT * FROM leads WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM leads ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
    return {"items": [lead_dict(row) for row in rows], "count": len(rows)}


@app.patch("/api/v1/leads/{lead_id}/status", dependencies=[Depends(require_api_key)])
def update_status(lead_id: str, payload: StatusUpdate):
    timestamp = now_iso()
    with connect_db() as db:
        row = db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Lead not found")
        previous = row["status"]
        db.execute(
            "UPDATE leads SET status = ?, updated_at = ? WHERE id = ?",
            (payload.status, timestamp, lead_id),
        )
        db.execute(
            "INSERT INTO audit_events (lead_id, event_type, details, created_at) VALUES (?, ?, ?, ?)",
            (
                lead_id,
                "lead.status_changed",
                json.dumps({"from": previous, "to": payload.status}),
                timestamp,
            ),
        )
        updated = db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
    return {"lead": lead_dict(updated)}


@app.get("/api/v1/dashboard/summary", dependencies=[Depends(require_api_key)])
def dashboard_summary():
    with connect_db() as db:
        total = db.execute("SELECT COUNT(*) AS n FROM leads").fetchone()["n"]
        by_status = {
            row["status"]: row["n"]
            for row in db.execute(
                "SELECT status, COUNT(*) AS n FROM leads GROUP BY status"
            ).fetchall()
        }
        by_channel = {
            row["channel"]: row["n"]
            for row in db.execute(
                "SELECT channel, COUNT(*) AS n FROM leads GROUP BY channel"
            ).fetchall()
        }
        high_priority = db.execute(
            "SELECT COUNT(*) AS n FROM leads WHERE priority = 'high'"
        ).fetchone()["n"]
        open_followups = db.execute(
            "SELECT COUNT(*) AS n FROM leads WHERE status IN ('new', 'contacted', 'qualified')"
        ).fetchone()["n"]
    return {
        "total_leads": total,
        "high_priority_leads": high_priority,
        "open_followups": open_followups,
        "by_status": by_status,
        "by_channel": by_channel,
    }
