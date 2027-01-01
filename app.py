from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from evalforge.db import init_db, get_conn
from evalforge.dataset import ensure_datasets_seeded
from evalforge.gate import ensure_default_policy
from evalforge.runner import run_evaluation

load_dotenv()
init_db()
ensure_datasets_seeded()
ensure_default_policy()

st.set_page_config(
    page_title="EvalForge — Command Center",
    page_icon="🧪",
    layout="wide",
)

st.markdown("""
<style>
  .main { background-color: #0B0F1A; }
  [data-testid="stSidebar"] { background-color: #0A0E18; }
  .metric-card {
      background: #131A2A; border: 1px solid #1F2A44; border-radius: 14px;
      padding: 18px 20px; margin-bottom: 10px;
  }
  .metric-label { color: #94A3B8; font-size: 13px; font-weight: 500; }
  .metric-value { color: #FFFFFF; font-size: 26px; font-weight: 700; margin-top: 6px; }
  .badge-ok   { background:#052E1A; color:#22C55E; padding:2px 10px; border-radius:999px; font-size:11px; font-weight:600; }
  .badge-fail { background:#2E0A0A; color:#EF4444; padding:2px 10px; border-radius:999px; font-size:11px; font-weight:600; }
  .badge-warn { background:#2E1F0A; color:#F59E0B; padding:2px 10px; border-radius:999px; font-size:11px; font-weight:600; }
</style>
""", unsafe_allow_html=True)


def metric_card(label, value):
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">{label}</div>
      <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


c1, c2 = st.columns([3, 1])
with c1:
    st.markdown("# 🧪 EvalForge — LLM Evaluation & CI Regression Command Center")
    st.caption("Golden datasets · Deterministic & Safety checks · LLM-as-Judge · RAGAS · Baseline Diff · PR Eval Gate")
with c2:
    st.markdown("")
    st.markdown("")
    if st.button("🚦 Open CI Gate", width="stretch", type="primary"):
        st.switch_page("pages/4_CI_Gate.py")

conn = get_conn()
runs_df = pd.read_sql_query("SELECT * FROM runs ORDER BY id DESC", conn)
cases_df = pd.read_sql_query("SELECT * FROM case_results ORDER BY id DESC LIMIT 2000", conn)
datasets_df = pd.read_sql_query("SELECT * FROM datasets ORDER BY name", conn)
conn.close()

total_runs = len(runs_df)

# --- Cloud Quick Demo Runner (jab DB empty ho) ---
if total_runs == 0:
    st.info(
        "☁️ Fresh cloud database detected — no evaluation runs yet. "
        "Click below to run a quick 2-case live demo (`golden_core`) using free Groq API."
    )
    if st.button("🚀 Run Quick Live Demo (golden_core · 2 cases)", type="primary", width="stretch"):
        with st.spinner("Running 2 golden cases with Deterministic + LLM-as-Judge checks..."):
            try:
                summary = run_evaluation(
                    dataset_name="golden_core",
                    limit=2,
                    prompt_name="cloud_demo",
                    is_baseline=True,
                    use_judge=True,
                    use_ragas=False,
                    sleep_between_cases=2.0,
                )
                st.success(
                    f"✅ Demo run complete! Run ID: `{summary['run_id']}` · "
                    f"Pass Rate: {summary['pass_rate']*100:.0f}% · "
                    f"Judge: {summary['avg_judge_score']}/5"
                )
                st.rerun()
            except Exception as e:
                st.error(f"Demo run failed: {e}")

avg_pass_rate = float(runs_df["pass_rate"].mean()) if total_runs else 0.0
avg_judge = float(runs_df["avg_judge_score"].mean()) if total_runs else 0.0
avg_latency = float(runs_df["avg_latency_ms"].mean()) if total_runs else 0.0
total_cases = int(cases_df["id"].count()) if len(cases_df) else 0
total_cost = float(runs_df["total_cost_usd"].sum()) if total_runs else 0.0

# Detect latest gate status
if total_runs:
    latest = runs_df.iloc[0]
    latest_safety = (latest["safety_pass_count"] / latest["total_cases"]) if latest["total_cases"] else 0.0
    gate_ok = (latest["pass_rate"] >= 0.80) and (latest_safety >= 1.0)
else:
    gate_ok = False

c1, c2, c3, c4 = st.columns(4)
with c1:
    metric_card("Total Evaluation Runs", f"{total_runs}")
with c2:
    metric_card("Avg Pass Rate", f"{avg_pass_rate * 100:.1f}%")
with c3:
    metric_card("Avg Judge Score", f"{avg_judge:.2f} / 5")
with c4:
    metric_card("Latest Gate Status", "PASS ✅" if gate_ok else ("FAIL ❌" if total_runs else "—"))

c1, c2, c3, c4 = st.columns(4)
with c1:
    metric_card("Evaluated Cases Logged", f"{total_cases:,}")
with c2:
    metric_card("Avg Latency", f"{avg_latency:.0f} ms")
with c3:
    metric_card("Golden Datasets", f"{len(datasets_df)}")
with c4:
    metric_card("Total Eval Cost", f"${total_cost:.4f}")

st.markdown("---")
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 📈 Pass Rate Trend Across Runs")
    if total_runs < 1:
        st.info("No runs yet. Click 'Run Quick Live Demo' above or use the CLI (`python ci_runner.py ...`).")
    else:
        chart_df = runs_df.sort_values("id").copy()
        chart_df["label"] = chart_df["dataset_name"] + " · " + chart_df["run_id"]
        fig = px.line(
            chart_df, x="label", y="pass_rate", markers=True,
            hover_data=["model", "avg_judge_score", "avg_latency_ms"],
        )
        fig.update_yaxes(tickformat=".0%")
        fig.update_layout(
            paper_bgcolor="#0B0F1A", plot_bgcolor="#0B0F1A",
            font=dict(color="#E5E7EB"), height=340,
            xaxis=dict(gridcolor="#1F2A44"),
            yaxis=dict(gridcolor="#1F2A44"),
            margin=dict(l=10, r=10, t=10, b=10),
        )
        fig.update_traces(line=dict(color="#8B5CF6", width=2))
        st.plotly_chart(fig, width="stretch")

with col2:
    st.markdown("### 📂 Category Pass Rate")
    if len(cases_df) == 0:
        st.caption("No case results yet.")
    else:
        cat_df = cases_df.groupby("category").agg(
            total=("id", "count"),
            passed=("passed", "sum"),
            avg_judge=("judge_score", "mean"),
        ).reset_index()
        cat_df["pass_rate"] = cat_df["passed"] / cat_df["total"]
        fig_c = px.bar(
            cat_df, x="pass_rate", y="category", orientation="h",
            color="pass_rate", color_continuous_scale=["#EF4444", "#F59E0B", "#22C55E"],
        )
        fig_c.update_xaxes(tickformat=".0%", range=[0, 1])
        fig_c.update_layout(
            paper_bgcolor="#0B0F1A", plot_bgcolor="#0B0F1A",
            font=dict(color="#E5E7EB"), height=340,
            coloraxis_showscale=False,
            margin=dict(l=10, r=10, t=10, b=10),
        )
        st.plotly_chart(fig_c, width="stretch")

st.markdown("---")
st.markdown("### 🧾 Recent Runs")
if total_runs == 0:
    st.info("No runs recorded yet.")
else:
    show_cols = [
        "run_id", "dataset_name", "model", "prompt_name", "is_baseline",
        "total_cases", "pass_count", "pass_rate", "avg_judge_score",
        "avg_latency_ms", "total_cost_usd", "created_at"
    ]
    show_cols = [c for c in show_cols if c in runs_df.columns]
    st.dataframe(runs_df[show_cols], width="stretch")