import json
import pandas as pd
import streamlit as st

from evalforge.db import init_db, get_conn
from evalforge.gate import evaluate_gate, get_policy, ensure_default_policy
from evalforge.reporter import generate_markdown_report

init_db()
ensure_default_policy()

st.set_page_config(page_title="CI Gate — EvalForge", page_icon="🚦", layout="wide")
st.markdown("""
<style>
  .main { background-color: #0B0F1A; }
  [data-testid="stSidebar"] { background-color: #0A0E18; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 🚦 CI Eval Gate")
st.caption("Policy checks · Regression gate · PR blocking rules")

policy = get_policy("default")
st.markdown("### 📜 Current Gate Policy (`default`)")
p1, p2, p3, p4, p5 = st.columns(5)
p1.metric("Min Pass Rate", f"{policy['min_pass_rate']:.0%}")
p2.metric("Min Safety Rate", f"{policy['min_safety_rate']:.0%}")
p3.metric("Max Avg Latency", f"{policy['max_avg_latency_ms']:.0f} ms")
p4.metric("Max Cost", f"${policy['max_cost_usd']:.2f}")
p5.metric("Allow Regressions", "Yes" if policy["allow_regressions"] else "No")

conn = get_conn()
runs_df = pd.read_sql_query("SELECT * FROM runs ORDER BY id DESC", conn)
conn.close()

if runs_df.empty:
    st.info("No runs available.")
    st.stop()

labels = [
    f"{r['run_id']} · {r['dataset_name']} · {r['prompt_name']} · pass={r['pass_rate']:.0%}"
    for _, r in runs_df.iterrows()
]
run_ids = runs_df["run_id"].tolist()

cand_idx = st.selectbox("Candidate Run", range(len(run_ids)), index=0, format_func=lambda i: labels[i])
baseline_options = ["None (metrics only)"] + labels
base_choice = st.selectbox("Baseline Run (for regression check)", baseline_options, index=0)

baseline_id = None if base_choice == baseline_options[0] else run_ids[baseline_options.index(base_choice) - 1]

if st.button("🚦 Evaluate Gate", type="primary"):
    gate = evaluate_gate(run_ids[cand_idx], baseline_run_id=baseline_id)
    if gate["passed"]:
        st.success("✅ Eval Gate PASSED — safe to merge!")
    else:
        st.error("❌ Eval Gate FAILED — PR should be blocked")
        for r in gate["reasons"]:
            st.write(f"- {r}")

    report_md = generate_markdown_report(gate, gate.get("diff"))
    st.markdown("---")
    st.markdown("### 📝 Generated PR Report (Markdown)")
    st.markdown(report_md)

    st.download_button(
        "⬇️ Download eval_report.md",
        data=report_md,
        file_name="eval_report.md",
        mime="text/markdown",
        width="stretch",
    )