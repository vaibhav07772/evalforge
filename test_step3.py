from evalforge.runner import run_evaluation, get_run_summary

print("Running golden_rag (all 4) with LLM-Judge + RAGAS...")
summary_rag = run_evaluation("golden_rag", use_judge=True, use_ragas=True)
print("RAG SUMMARY:", summary_rag)

_, cases = get_run_summary(summary_rag["run_id"])
print("\nPer-case RAG details:")
for c in cases:
    status = "PASS" if c["passed"] else "FAIL"
    print(
        f"[{status}] {c['case_id']} | judge={c['judge_score']} | "
        f"faith={c['ragas_faithfulness']} | rel={c['ragas_answer_relevancy']} | "
        f"ctx_prec={c['ragas_context_precision']} | err={c['error']}"
    )
    print("   output:", (c["output_text"] or "")[:120].replace("\n", " "))

print("\nRunning golden_core (llm_judge cases) ...")
summary_core = run_evaluation("golden_core", limit=3, use_judge=True, use_ragas=False)
print("CORE SUMMARY:", summary_core)