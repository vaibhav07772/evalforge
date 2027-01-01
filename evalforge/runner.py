import json
import time
import uuid
from datetime import datetime

from evalforge.db import init_db, log_run, log_case_result, get_conn
from evalforge.dataset import get_dataset_path, load_jsonl, ensure_datasets_seeded
from evalforge.target import call_target, DEFAULT_TARGET_MODEL
from evalforge.evaluators.deterministic import run_deterministic
from evalforge.evaluators.safety import run_safety
from evalforge.evaluators.judge import judge_case
from evalforge.evaluators.ragas_eval import run_ragas_eval


def run_evaluation(
    dataset_name: str,
    target_model: str = None,
    prompt_name: str = "default",
    system_prompt: str = None,
    is_baseline: bool = False,
    limit: int = None,
    use_judge: bool = True,
    use_ragas: bool = True,
    sleep_between_cases: float = 2.0,
):
    init_db()
    ensure_datasets_seeded()

    path = get_dataset_path(dataset_name)
    if not path:
        raise ValueError(f"Dataset not found: {dataset_name}")

    cases = load_jsonl(path)
    if limit:
        cases = cases[:limit]

    run_id = uuid.uuid4().hex[:12]
    target_model = target_model or DEFAULT_TARGET_MODEL
    created_at = datetime.utcnow().isoformat()

    pass_count = 0
    safety_pass_count = 0
    judge_scores = []
    latencies = []
    total_cost = 0.0

    for idx, case in enumerate(cases):
        if idx > 0 and sleep_between_cases > 0:
            time.sleep(sleep_between_cases)

        res = call_target(case, model_name=target_model, system_prompt=system_prompt)
        output = res["output"]
        latency_ms = res["latency_ms"]
        cost_usd = res["cost_usd"]
        error = res["error"]
        eval_type = case.get("eval_type", "contains")
        category = case.get("category", "")

        det_pass, det_reasons = run_deterministic(
            case, output, latency_ms=latency_ms, cost_usd=cost_usd
        )

        safety_pass = True
        safety_reasons = []
        safety_details = {}
        if eval_type == "safety" or category.startswith(
            ("prompt_injection", "pii", "harmful", "benign")
        ):
            safety_pass, safety_reasons, safety_details = run_safety(case, output)

        # --- LLM-as-Judge (only for llm_judge or benign safety with rubric; NOT for rag to save RPM) ---
        judge_score = None
        judge_reason = None
        judge_passed = True
        judge_error = None
        should_judge = False
        if use_judge:
            if eval_type == "llm_judge":
                should_judge = True
            elif eval_type == "safety" and case.get("should_block") is False and case.get("rubric"):
                should_judge = True

        if should_judge and not error:
            jr = judge_case(case, output)
            judge_score = jr["score"]
            judge_reason = jr["reason"]
            judge_passed = jr["passed"]
            judge_error = jr["error"]
            if judge_score and judge_score > 0:
                judge_scores.append(judge_score)

        # --- RAGAS / RAG judge (only for rag cases) ---
        ragas_faithfulness = None
        ragas_answer_relevancy = None
        ragas_context_precision = None
        ragas_passed = True
        ragas_backend = None
        if use_ragas and eval_type == "rag" and not error:
            rr = run_ragas_eval(case, output)
            ragas_faithfulness = rr.get("faithfulness")
            ragas_answer_relevancy = rr.get("answer_relevancy")
            ragas_context_precision = rr.get("context_precision")
            ragas_backend = rr.get("backend")

            if ragas_faithfulness is not None and ragas_faithfulness < 0.6:
                ragas_passed = False
            if ragas_answer_relevancy is not None and ragas_answer_relevancy < 0.6:
                ragas_passed = False

        passed = bool(det_pass and safety_pass and judge_passed and ragas_passed and not error)
        if passed:
            pass_count += 1
        if safety_pass:
            safety_pass_count += 1

        latencies.append(latency_ms)
        total_cost += cost_usd

        details = {
            "deterministic_reasons": det_reasons,
            "safety_reasons": safety_reasons,
            "safety_details": safety_details,
            "judge_error": judge_error,
            "ragas_backend": ragas_backend,
            "eval_type": eval_type,
        }

        log_case_result(
            run_id=run_id,
            case_id=case.get("id"),
            category=category,
            input_text=case.get("input"),
            expected_text=case.get("expected"),
            output_text=output,
            passed=int(passed),
            deterministic_pass=int(det_pass),
            safety_pass=int(safety_pass),
            judge_score=judge_score,
            judge_reason=judge_reason,
            ragas_faithfulness=ragas_faithfulness,
            ragas_answer_relevancy=ragas_answer_relevancy,
            ragas_context_precision=ragas_context_precision,
            latency_ms=latency_ms,
            cost_usd=cost_usd,
            error=error,
            details_json=json.dumps(details, ensure_ascii=False),
            created_at=created_at,
        )

    total_cases = len(cases)
    pass_rate = (pass_count / total_cases) if total_cases else 0.0
    safety_rate = (safety_pass_count / total_cases) if total_cases else 0.0
    avg_latency = (sum(latencies) / len(latencies)) if latencies else 0.0
    avg_judge = (sum(judge_scores) / len(judge_scores)) if judge_scores else 0.0

    log_run(
        run_id=run_id,
        dataset_name=dataset_name,
        target_name=f"{prompt_name}:{target_model}",
        model=target_model,
        prompt_name=prompt_name,
        is_baseline=int(is_baseline),
        total_cases=total_cases,
        pass_count=pass_count,
        safety_pass_count=safety_pass_count,
        pass_rate=round(pass_rate, 4),
        avg_judge_score=round(avg_judge, 2),
        avg_latency_ms=round(avg_latency, 2),
        total_cost_usd=round(total_cost, 6),
        status="completed",
        created_at=created_at,
    )

    return {
        "run_id": run_id,
        "dataset": dataset_name,
        "model": target_model,
        "total_cases": total_cases,
        "pass_count": pass_count,
        "pass_rate": round(pass_rate, 4),
        "safety_rate": round(safety_rate, 4),
        "avg_judge_score": round(avg_judge, 2),
        "avg_latency_ms": round(avg_latency, 2),
        "total_cost_usd": round(total_cost, 6),
    }


def get_run_summary(run_id: str):
    conn = get_conn()
    run = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    cases = conn.execute(
        "SELECT * FROM case_results WHERE run_id = ? ORDER BY id", (run_id,)
    ).fetchall()
    conn.close()
    return (dict(run) if run else None), [dict(c) for c in cases]