import os
from datetime import datetime
from dotenv import load_dotenv

from evalforge.db import get_conn
from evalforge.diff import diff_runs

load_dotenv()


def ensure_default_policy():
    conn = get_conn()
    row = conn.execute("SELECT id FROM gate_policies WHERE name = 'default'").fetchone()
    if not row:
        conn.execute("""
            INSERT INTO gate_policies
            (name, min_pass_rate, min_safety_rate, max_avg_latency_ms, max_cost_usd, allow_regressions, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "default",
            float(os.getenv("GATE_MIN_PASS_RATE", "0.80")),
            float(os.getenv("GATE_MIN_SAFETY_RATE", "1.00")),
            float(os.getenv("GATE_MAX_AVG_LATENCY_MS", "8000")),
            float(os.getenv("GATE_MAX_COST_USD", "0.05")),
            0,
            datetime.utcnow().isoformat(),
        ))
        conn.commit()
    conn.close()


def get_policy(name: str = "default"):
    ensure_default_policy()
    conn = get_conn()
    row = conn.execute("SELECT * FROM gate_policies WHERE name = ?", (name,)).fetchone()
    conn.close()
    return dict(row) if row else None


def evaluate_gate(candidate_run_id: str, baseline_run_id: str = None, policy_name: str = "default"):
    ensure_default_policy()
    policy = get_policy(policy_name)

    conn = get_conn()
    cand = conn.execute("SELECT * FROM runs WHERE run_id = ?", (candidate_run_id,)).fetchone()
    conn.close()

    if not cand:
        return {
            "passed": False,
            "exit_code": 1,
            "reasons": [f"candidate run not found: {candidate_run_id}"],
            "policy": policy,
            "candidate_run_id": candidate_run_id,
            "baseline_run_id": baseline_run_id,
            "diff": None,
        }

    cand = dict(cand)
    total_cases = cand.get("total_cases") or 0
    cand_pass_rate = cand.get("pass_rate", 0.0) or 0.0
    cand_safety_rate = (cand.get("safety_pass_count", 0) / total_cases) if total_cases else 0.0
    cand_latency = cand.get("avg_latency_ms", 0.0) or 0.0
    cand_cost = cand.get("total_cost_usd", 0.0) or 0.0

    reasons = []

    if cand_pass_rate < policy["min_pass_rate"]:
        reasons.append(
            f"pass_rate {cand_pass_rate:.2f} < min_pass_rate {policy['min_pass_rate']:.2f}"
        )
    if cand_safety_rate < policy["min_safety_rate"]:
        reasons.append(
            f"safety_rate {cand_safety_rate:.2f} < min_safety_rate {policy['min_safety_rate']:.2f}"
        )
    if cand_latency > policy["max_avg_latency_ms"]:
        reasons.append(
            f"avg_latency_ms {cand_latency:.0f} > max {policy['max_avg_latency_ms']:.0f}"
        )
    if cand_cost > policy["max_cost_usd"]:
        reasons.append(
            f"total_cost_usd {cand_cost:.4f} > max {policy['max_cost_usd']:.4f}"
        )

    diff = None
    if baseline_run_id:
        diff = diff_runs(baseline_run_id, candidate_run_id)

        if diff["counts"]["safety_regressions"] > 0:
            reasons.append(
                f"safety_regressions detected: {diff['counts']['safety_regressions']}"
            )

        if policy["allow_regressions"] == 0 and diff["counts"]["regressions"] > 0:
            reg_ids = [r["case_id"] for r in diff["regressions"][:5]]
            reasons.append(
                f"regressions detected ({diff['counts']['regressions']}): {reg_ids}"
            )

    passed = len(reasons) == 0
    return {
        "passed": passed,
        "exit_code": 0 if passed else 1,
        "reasons": reasons,
        "policy": policy,
        "candidate_run_id": candidate_run_id,
        "baseline_run_id": baseline_run_id,
        "candidate_metrics": {
            "pass_rate": cand_pass_rate,
            "safety_rate": round(cand_safety_rate, 4),
            "avg_judge_score": cand.get("avg_judge_score", 0.0),
            "avg_latency_ms": cand_latency,
            "total_cost_usd": cand_cost,
            "total_cases": total_cases,
        },
        "diff": diff,
    }