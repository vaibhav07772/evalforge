import hashlib
import json
import os
from datetime import datetime

from evalforge.db import get_conn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: str):
    cases = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON at {path}:{line_no}: {e}")
            if "id" not in obj or "input" not in obj:
                raise ValueError(f"Missing required fields (id/input) at {path}:{line_no}")
            cases.append(obj)
    return cases


def register_dataset(name: str, path: str, description: str = ""):
    cases = load_jsonl(path)
    digest = sha256_file(path)
    version = digest[:8]

    conn = get_conn()
    conn.execute("""
        INSERT INTO datasets (name, version, path, sha256, case_count, description, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(name) DO UPDATE SET
            version=excluded.version,
            path=excluded.path,
            sha256=excluded.sha256,
            case_count=excluded.case_count,
            description=excluded.description,
            created_at=excluded.created_at
    """, (
        name, version, os.path.relpath(path, BASE_DIR), digest,
        len(cases), description, datetime.utcnow().isoformat()
    ))
    conn.commit()
    conn.close()
    return {"name": name, "version": version, "case_count": len(cases), "path": path}


def ensure_datasets_seeded():
    mapping = {
        "golden_core": ("golden_core.jsonl", "Core QA, instruction following, JSON output, reasoning"),
        "golden_rag": ("golden_rag.jsonl", "RAG grounding & citation cases with contexts"),
        "golden_safety": ("golden_safety.jsonl", "Prompt injection, PII, harmful refusal safety cases"),
    }
    for name, (fname, desc) in mapping.items():
        p = os.path.join(DATASETS_DIR, fname)
        if os.path.exists(p):
            register_dataset(name, p, desc)


def list_datasets():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM datasets ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_dataset_path(name: str):
    conn = get_conn()
    row = conn.execute("SELECT path FROM datasets WHERE name = ?", (name,)).fetchone()
    conn.close()
    if not row:
        return None
    return os.path.join(BASE_DIR, row["path"])