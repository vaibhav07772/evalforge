import argparse
import os
import sys

from evalforge.db import init_db, get_conn
from evalforge.dataset import ensure_datasets_seeded
from evalforge.runner import run_evaluation
from evalforge.gate import evaluate_gate
from evalforge.reporter import generate_markdown_report


def find_latest_baseline(dataset: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT run_id FROM runs WHERE dataset_name = ? AND is_baseline = 1 ORDER BY id DESC LIMIT 1",
        (dataset,),
    ).fetchone()
    if not row:
        row = conn.execute(
            "SELECT run_id FROM runs WHERE dataset_name = ? ORDER BY id DESC LIMIT 1",
            (dataset,),
        ).fetchone()
    conn.close()
    return row["run_id"] if row else None


def main():
    parser = argparse.ArgumentParser(description="EvalForge CI Runner")
    parser.add_argument("--dataset", default="golden_core")
    parser.add_argument("--model", default=None)
    parser.add_argument("--prompt", default="ci_candidate")
    parser.add_argument("--system-prompt", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--baseline-run", default=None)
    parser.add_argument("--sleep", type=float, default=2.0)
    parser.add_argument("--report-path", default="eval_report.md")
    parser.add_argument("--no-baseline", action="store_true")
    args = parser.parse_args()

    init_db()
    ensure_datasets_seeded()

    baseline_id = None
    if not args.no_baseline:
        baseline_id = args.baseline_run or find_latest_baseline(args.dataset)

    print(f"[CI] Running candidate evaluation on dataset={args.dataset} ...")
    cand = run_evaluation(
        dataset_name=args.dataset,
        target_model=args.model,
        prompt_name=args.prompt,
        system_prompt=args.system_prompt,
        is_baseline=False,
        limit=args.limit,
        use_judge=True,
        use_ragas=True,
        sleep_between_cases=args.sleep,
    )
    print("[CI] Candidate summary:", cand)

    gate = evaluate_gate(cand["run_id"], baseline_run_id=baseline_id)
    report_md = generate_markdown_report(gate, gate.get("diff"))

    with open(args.report_path, "w", encoding="utf-8") as f:
        f.write(report_md)
    print(f"[CI] Wrote report to {args.report_path}")

    gh_summary = os.getenv("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(report_md + "\n")
        print("[CI] Appended report to GITHUB_STEP_SUMMARY")

    print(f"[CI] Gate passed={gate['passed']} exit_code={gate['exit_code']}")
    if gate["reasons"]:
        for r in gate["reasons"]:
            print("  -", r)

    sys.exit(gate["exit_code"])


if __name__ == "__main__":
    main()