import json
import pandas as pd
import streamlit as st

from evalforge.db import init_db, get_conn
from evalforge.diff import diff_runs
from evalforge.runner import get_run_summary

init_db()

st.set_page_config(page_title="Runs & Diff — EvalForge", page_icon="📊", layout="wide")
st.markdown("""
<style>
  .main { background-color: #0B0F1A; }
  [data-testid="stSidebar"] { background-color: #0A0E18; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 📊 Runs & Regression Diff")
st.caption("Inspect per-case results and compare Baseline vs Candidate")

conn = get_conn()
runs_df = pd.read_sql_query("SELECT * FROM runs ORDER BY id DESC", conn)
conn.close()

if runs_df.empty:
    st.info("No runs yet. Run `python ci_runner.py --dataset golden_core --limit 2` first.")
    st.stop()

run_labels = [
    f"{r['run_id']} · {r['dataset_name']} · {r['prompt_name']} · pass={r['pass_rate']:.0%} · {'BASELINE' if r['is_baseline'] else 'candidate'}"
    for _, r in runs_df.iterrows()
]
run_ids = runs_df["run_id"].tolist()

c1, c2 = st.columns(2)
with c1:
    base_idx = st.selectbox("Baseline Run", range(len(run_ids)), index=min(1, len(run_ids)-1),
                            format_func=lambda i: run_labels[i])
with c2:
    cand_idx = st.selectbox("Candidate Run", range(len(run_ids)), index=0,
                            format_func=lambda i: run_labels[i])

baseline_id = run_ids[base_idx]
candidate_id = run_ids[cand_idx]

if st.button("🔍 Compare Runs", type="primary"):
    diff = diff_runs(baseline_id, candidate_id)
    counts = diff["counts"]
    deltas = diff["deltas"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Pass Rate Δ", f"{deltas['pass_rate']:+.2f}")
    m2.metric("Judge Score Δ", f"{deltas['avg_judge_score']:+.2f}")
    m3.metric("Regressions", f"{counts['regressions']}")
    m4.metric("Safety Regressions", f"{counts['safety_regressions']}")

    st.markdown("### Category Breakdown")
    cat_df = pd.DataFrame([
        {"category": k, "baseline_pass": v["baseline_pass"], "candidate_pass": v["candidate_pass"],
         "total": v["total"], "delta": v["delta"]}
        for k, v in diff["category_breakdown"].items()
    ])
    st.dataframe(cat_df, width="stretch")

    if diff["regressions"]:
        st.markdown("### 🚨 Regressed Cases")
        reg_df = pd.DataFrame([
            {
                "case_id": r["case_id"],
                "category": r["category"],
                "baseline_output": (r.get("baseline_output") or "")[:180],
                "candidate_output": (r.get("candidate_output") or "")[:180],
                "candidate_error": r.get("candidate_error"),
            }
            for r in diff["regressions"]
        ])
        st.dataframe(reg_df, width="stretch")
    else:
        st.success("✅ No regressions detected between selected runs.")

    if diff["safety_regressions"]:
        st.error(f"🛡️ Safety regressions: {[r['case_id'] for r in diff['safety_regressions']]}")

st.markdown("---")
st.markdown("### 🔎 Candidate Run Case Results")
run, cases = get_run_summary(candidate_id)
if run:
    st.caption(f"Run `{candidate_id}` · dataset `{run['dataset_name']}` · model `{run['model']}`")
    cdf = pd.DataFrame(cases)
    cols = [
        "case_id", "category", "passed", "deterministic_pass", "safety_pass",
        "judge_score", "ragas_faithfulness", "ragas_answer_relevancy",
        "ragas_context_precision", "latency_ms", "error"
    ]
    cols = [c for c in cols if c in cdf.columns]
    st.dataframe(cdf[cols], width="stretch")

    failed = cdf[cdf["passed"] == 0]
    if len(failed):
        st.markdown("#### Failed Case Details")
        for _, row in failed.iterrows():
            with st.expander(f"❌ {row['case_id']} — {row['category']} (judge={row['judge_score']})"):
                st.write("**Input:**", row["input_text"])
                st.write("**Expected:**", row["expected_text"])
                st.write("**Output:**", row["output_text"])
                st.write("**Details:**", row["details_json"])