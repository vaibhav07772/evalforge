import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "evalforge.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            version TEXT,
            path TEXT,
            sha256 TEXT,
            case_count INTEGER DEFAULT 0,
            description TEXT,
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT UNIQUE NOT NULL,
            dataset_name TEXT,
            target_name TEXT,
            model TEXT,
            prompt_name TEXT,
            is_baseline INTEGER DEFAULT 0,
            total_cases INTEGER DEFAULT 0,
            pass_count INTEGER DEFAULT 0,
            safety_pass_count INTEGER DEFAULT 0,
            pass_rate REAL DEFAULT 0.0,
            avg_judge_score REAL DEFAULT 0.0,
            avg_latency_ms REAL DEFAULT 0.0,
            total_cost_usd REAL DEFAULT 0.0,
            status TEXT DEFAULT 'completed',
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS case_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            case_id TEXT NOT NULL,
            category TEXT,
            input_text TEXT,
            expected_text TEXT,
            output_text TEXT,
            passed INTEGER DEFAULT 0,
            deterministic_pass INTEGER DEFAULT 0,
            safety_pass INTEGER DEFAULT 0,
            judge_score REAL,
            judge_reason TEXT,
            ragas_faithfulness REAL,
            ragas_answer_relevancy REAL,
            ragas_context_precision REAL,
            latency_ms REAL DEFAULT 0,
            cost_usd REAL DEFAULT 0,
            error TEXT,
            details_json TEXT,
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS gate_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            min_pass_rate REAL DEFAULT 0.80,
            min_safety_rate REAL DEFAULT 1.00,
            max_avg_latency_ms REAL DEFAULT 8000,
            max_cost_usd REAL DEFAULT 0.05,
            allow_regressions INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def log_run(**kwargs):
    conn = get_conn()
    columns = ",".join(kwargs.keys())
    placeholders = ",".join(["?"] * len(kwargs))
    conn.execute(f"INSERT INTO runs ({columns}) VALUES ({placeholders})", list(kwargs.values()))
    conn.commit()
    conn.close()


def log_case_result(**kwargs):
    conn = get_conn()
    columns = ",".join(kwargs.keys())
    placeholders = ",".join(["?"] * len(kwargs))
    conn.execute(f"INSERT INTO case_results ({columns}) VALUES ({placeholders})", list(kwargs.values()))
    conn.commit()
    conn.close()