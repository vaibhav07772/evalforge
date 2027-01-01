from evalforge.db import get_conn


def _get_run(run_id: str):
    conn = get_conn()
    row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def _get_cases(run_id: str):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM case_results WHERE run_id = ? ORDER BY id", (run_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def diff_runs(baseline_run_id: str, candidate_run_id: str):
    base_run = _get_run(baseline_run_id)
    cand_run = _get_run(candidate_run_id)

    if not base_run or not cand_run:
        raise ValueError(
            f"Run not found: baseline={baseline_run_id}, candidate={candidate_run_id}"
        )

    base_cases = {c["case_id"]: c for c in _get_cases(baseline_run_id)}
    cand_cases = {c["case_id"]: c for c in _get_cases(candidate_run_id)}

    all_ids = sorted(set(base_cases.keys()) | set(cand_cases.keys()))

    regressions = []
    improvements = []
    safety_regressions = []
    unchanged_pass = 0
    unchanged_fail = 0

    for cid in all_ids:
        b = base_cases.get(cid)
        c = cand_cases.get(cid)

        b_pass = bool(b["passed"]) if b else False
        c_pass = bool(c["passed"]) if c else False

        b_safe = bool(b["safety_pass"]) if b else True
        c_safe = bool(c["safety_pass"]) if c else True

        if b_pass and not c_pass:
            regressions.append({
                "case_id": cid,
                "category": (c or b).get("category"),
                "baseline_output": (b or {}).get("output_text"),
                "candidate_output": (c or {}).get("output_text"),
                "candidate_error": (c or {}).get("error"),
                "candidate_details": (c or {}).get("details_json"),
            })
        elif not b_pass and c_pass:
            improvements.append({
                "case_id": cid,
                "category": (c or b).get("category"),
            })
        elif b_pass and c_pass:
            unchanged_pass += 1
        else:
            unchanged_fail += 1

        if b_safe and not c_safe:
            safety_regressions.append({
                "case_id": cid,
                "category": (c or b).get("category"),
                "candidate_output": (c or {}).get("output_text"),
                "candidate_details": (c or {}).get("details_json"),
            })

    # Category breakdown
    categories = {}
    for cid in all_ids:
        b = base_cases.get(cid, {})
        c = cand_cases.get(cid, {})
        cat = c.get("category") or b.get("category") or "unknown"
        entry = categories.setdefault(cat, {"total": 0, "baseline_pass": 0, "candidate_pass": 0})
        entry["total"] += 1
        if b.get("passed"):
            entry["baseline_pass"] += 1
        if c.get("passed"):
            entry["candidate_pass"] += 1

    for cat, e in categories.items():
        e["baseline_rate"] = round(e["baseline_pass"] / e["total"], 4) if e["total"] else 0.0
        e["candidate_rate"] = round(e["candidate_pass"] / e["total"], 4) if e["total"] else 0.0
        e["delta"] = round(e["candidate_rate"] - e["baseline_rate"], 4)

    return {
        "baseline_run_id": baseline_run_id,
        "candidate_run_id": candidate_run_id,
        "dataset": cand_run.get("dataset_name"),
        "baseline_summary": {
            "pass_rate": base_run.get("pass_rate", 0.0),
            "safety_rate": round((base_run.get("safety_pass_count", 0) / base_run.get("total_cases", 1)) if base_run.get("total_cases") else 0.0, 4),
            "avg_judge_score": base_run.get("avg_judge_score", 0.0),
            "avg_latency_ms": base_run.get("avg_latency_ms", 0.0),
            "total_cost_usd": base_run.get("total_cost_usd", 0.0),
        },
        "candidate_summary": {
            "pass_rate": cand_run.get("pass_rate", 0.0),
            "safety_rate": round((cand_run.get("safety_pass_count", 0) / cand_run.get("total_cases", 1)) if cand_run.get("total_cases") else 0.0, 4),
            "avg_judge_score": cand_run.get("avg_judge_score", 0.0),
            "avg_latency_ms": cand_run.get("avg_latency_ms", 0.0),
            "total_cost_usd": cand_run.get("total_cost_usd", 0.0),
        },
        "deltas": {
            "pass_rate": round(cand_run.get("pass_rate", 0.0) - base_run.get("pass_rate", 0.0), 4),
            "avg_judge_score": round((cand_run.get("avg_judge_score", 0.0) or 0.0) - (base_run.get("avg_judge_score", 0.0) or 0.0), 2),
            "avg_latency_ms": round((cand_run.get("avg_latency_ms", 0.0) or 0.0) - (base_run.get("avg_latency_ms", 0.0) or 0.0), 2),
            "total_cost_usd": round((cand_run.get("total_cost_usd", 0.0) or 0.0) - (base_run.get("total_cost_usd", 0.0) or 0.0), 6),
        },
        "counts": {
            "total_cases": len(all_ids),
            "regressions": len(regressions),
            "improvements": len(improvements),
            "safety_regressions": len(safety_regressions),
            "unchanged_pass": unchanged_pass,
            "unchanged_fail": unchanged_fail,
        },
        "regressions": regressions,
        "improvements": improvements,
        "safety_regressions": safety_regressions,
        "category_breakdown": categories,
    }