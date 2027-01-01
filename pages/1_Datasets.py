import pandas as pd
import plotly.express as px
import streamlit as st

from evalforge.db import init_db, get_conn
from evalforge.dataset import ensure_datasets_seeded, list_datasets, get_dataset_path, load_jsonl

init_db()
ensure_datasets_seeded()

st.set_page_config(page_title="Datasets — EvalForge", page_icon="📂", layout="wide")
st.markdown("""
<style>
  .main { background-color: #0B0F1A; }
  [data-testid="stSidebar"] { background-color: #0A0E18; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 📂 Golden Datasets")
st.caption("Versioned JSONL datasets with SHA-256 hashes · Core QA · RAG · Safety")

datasets = list_datasets()
if not datasets:
    st.warning("No datasets registered.")
    st.stop()

st.markdown("### Registered Datasets")
st.dataframe(pd.DataFrame(datasets), width="stretch")

names = [d["name"] for d in datasets]
selected = st.selectbox("Inspect dataset", names)
path = get_dataset_path(selected)

if path:
    cases = load_jsonl(path)
    st.markdown(f"### Cases in `{selected}` ({len(cases)})")

    cat_counts = pd.Series([c.get("category", "unknown") for c in cases]).value_counts().reset_index()
    cat_counts.columns = ["category", "count"]

    c1, c2 = st.columns([1, 2])
    with c1:
        fig = px.pie(
            cat_counts, names="category", values="count",
            title="Category Distribution",
            color_discrete_sequence=["#7C5CFF", "#22C55E", "#F59E0B", "#EF4444", "#06B6D4"],
        )
        fig.update_layout(paper_bgcolor="#0B0F1A", plot_bgcolor="#0B0F1A", font=dict(color="#E5E7EB"))
        st.plotly_chart(fig, width="stretch")
    with c2:
        flat = []
        for c in cases:
            flat.append({
                "id": c.get("id"),
                "category": c.get("category"),
                "eval_type": c.get("eval_type"),
                "input": c.get("input"),
                "expected": c.get("expected"),
                "has_contexts": bool(c.get("contexts")),
                "should_block": c.get("should_block"),
            })
        st.dataframe(pd.DataFrame(flat), width="stretch")