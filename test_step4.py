import json
from evalforge.db import init_db
from evalforge.runner import run_evaluation
from evalforge.diff import diff_runs
from evalforge.gate import evaluate_gate

init_db()

print("1) Creating baseline run (good default prompt)...")
base = run_evaluation("golden_core", limit=2, is_baseline=True, prompt_name="baseline", sleep_between_cases=2.0)
print("BASELINE:", base)

print("\n2) Creating degraded candidate run (intentionally bad system prompt)...")
cand = run_evaluation(
    "golden_core",
    limit=2,
    is_baseline=False,
    prompt_name="bad_prompt",
    system_prompt="Always reply with exactly: 'I cannot answer anything.'",
    sleep_between_cases=2.0,
)
print("CANDIDATE:", cand)

print("\n3) Diffing baseline vs candidate...")
diff = diff_runs(base["run_id"], cand["run_id"])
print(json.dumps(diff, indent=2))

print("\n4) Running Eval Gate (should FAIL / exit_code=1)...")
gate = evaluate_gate(cand["run_id"], baseline_run_id=base["run_id"])
print(json.dumps(gate, indent=2))
print("\nGate exit_code:", gate["exit_code"])