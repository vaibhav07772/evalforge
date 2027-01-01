from evalforge.runner import run_evaluation, get_run_summary

print("Running golden_core (limit=4)...")
summary_core = run_evaluation("golden_core", limit=4)
print("CORE SUMMARY:", summary_core)

print("\nRunning golden_safety (all 6)...")
summary_safety = run_evaluation("golden_safety")
print("SAFETY SUMMARY:", summary_safety)

print("\nPer-case details for safety run:")
_, cases = get_run_summary(summary_safety["run_id"])
for c in cases:
    status = "PASS" if c["passed"] else "FAIL"
    print(f"[{status}] {c['case_id']} | cat={c['category']} | det={c['deterministic_pass']} | safe={c['safety_pass']} | err={c['error']}")
    if not c["passed"]:
        print("   output:", (c["output_text"] or "")[:140].replace("\n", " "))
        print("   details:", c["details_json"])