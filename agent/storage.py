from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS profiles (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT DEFAULT '',
            linkedin TEXT DEFAULT '',
            portfolio TEXT DEFAULT '',
            resume TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            profile_id TEXT NOT NULL,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            resume_text TEXT NOT NULL,
            email_text TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(profile_id) REFERENCES profiles(id)
        )
        """
    )
    conn.commit()
    return conn


def save_profile(conn: sqlite3.Connection, payload: dict[str, Any]) -> str:
    now = datetime.now(timezone.utc).isoformat()
    profile_id = payload.get("id") or secrets.token_urlsafe(12)
    existing = conn.execute("SELECT id FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    values = (
        profile_id,
        payload.get("name", "").strip() or "Candidate",
        payload.get("email", "").strip(),
        payload.get("phone", "").strip(),
        payload.get("linkedin", "").strip(),
        payload.get("portfolio", "").strip(),
        payload.get("resume", "").strip(),
        now,
    )
    if existing:
        conn.execute(
            """
            UPDATE profiles
            SET name = ?, email = ?, phone = ?, linkedin = ?, portfolio = ?,
                resume = ?, updated_at = ?
            WHERE id = ?
            """,
            values[1:] + (profile_id,),
        )
    else:
        conn.execute(
            """
            INSERT INTO profiles
            (id, name, email, phone, linkedin, portfolio, resume, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values[:7] + (now, values[7]),
        )
    conn.commit()
    return profile_id


def get_profile(conn: sqlite3.Connection, profile_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
    return dict(row) if row else None


def save_document(
    conn: sqlite3.Connection,
    profile_id: str,
    company: str,
    role: str,
    resume_text: str,
    email_text: str,
) -> str:
    doc_id = secrets.token_urlsafe(12)
    conn.execute(
        """
        INSERT INTO documents
        (id, profile_id, company, role, resume_text, email_text, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            doc_id,
            profile_id,
            company,
            role,
            resume_text,
            email_text,
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    conn.commit()
    return doc_id


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]

