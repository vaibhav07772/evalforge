import pandas as pd
import plotly.express as px
import streamlit as st

from evalforge.db import init_db, get_conn

init_db()

st.set_page_config(page_title="Judge Calibration — EvalForge", page_icon="⚖️", layout="wide")
st.markdown("""
<style>
  .main { background-color: #0B0F1A; }
  [data-testid="stSidebar"] { background-color: #0A0E18; }
</style>
""", unsafe_allow_html=True)

st.markdown("# ⚖️ LLM-as-Judge & RAGAS Calibration")
st.caption("Score distributions · Judge vs deterministic agreement · RAGAS metrics")

conn = get_conn()
df = pd.read_sql_query("SELECT * FROM case_results ORDER BY id DESC LIMIT 2000", conn)
conn.close()

if df.empty:
    st.info("No case results yet.")
    st.stop()

judged = df[df["judge_score"].notna()]
rag = df[df["ragas_faithfulness"].notna()]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Judged Cases", len(judged))
c2.metric("Avg Judge Score", f"{judged['judge_score'].mean():.2f}" if len(judged) else "—")
c3.metric("RAG Scored Cases", len(rag))
c4.metric("Avg Faithfulness", f"{rag['ragas_faithfulness'].mean():.2f}" if len(rag) else "—")

st.markdown("---")
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🎯 Judge Score Distribution")
    if len(judged):
        hist = judged["judge_score"].value_counts().sort_index().reset_index()
        hist.columns = ["score", "count"]
        fig = px.bar(hist, x="score", y="count", text="count",
                     color="score", color_continuous_scale="Viridis")
        fig.update_layout(paper_bgcolor="#0B0F1A", plot_bgcolor="#0B0F1A",
                          font=dict(color="#E5E7EB"), coloraxis_showscale=False)
        st.plotly_chart(fig, width="stretch")
    else:
        st.caption("No judge scores recorded yet.")

with col2:
    st.markdown("### 📐 RAGAS Metrics (Avg by Category)")
    if len(rag):
        agg = rag.groupby("category")[
            ["ragas_faithfulness", "ragas_answer_relevancy", "ragas_context_precision"]
        ].mean().reset_index()
        melted = agg.melt(id_vars="category", var_name="metric", value_name="score")
        fig2 = px.bar(melted, x="category", y="score", color="metric", barmode="group")
        fig2.update_yaxes(range=[0, 1])
        fig2.update_layout(paper_bgcolor="#0B0F1A", plot_bgcolor="#0B0F1A", font=dict(color="#E5E7EB"))
        st.plotly_chart(fig2, width="stretch")
    else:
        st.caption("No RAGAS metrics recorded yet.")

st.markdown("---")
st.markdown("### ⚠️ Calibration Signals (Deterministic Pass but Low Judge Score)")
if len(judged):
    disagree = judged[(judged["deterministic_pass"] == 1) & (judged["judge_score"] < 3.5)]
    if len(disagree):
        st.dataframe(disagree[["case_id", "category", "deterministic_pass", "judge_score", "judge_reason", "output_text"]], width="stretch")
    else:
        st.success("No disagreements detected — deterministic and judge signals are aligned.")