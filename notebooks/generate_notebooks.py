import json
import os

os.makedirs("notebooks", exist_ok=True)


def make_nb(cells):
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code(text):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text.splitlines(keepends=True)}


nb1 = make_nb([
    md("# ⚖️ 01 — LLM-as-Judge Calibration\n\nCompare LLM-as-Judge scores against deterministic checks and inspect agreement/disagreement cases."),
    code("import pandas as pd\nimport plotly.express as px\nfrom evalforge.db import get_conn\n\nconn = get_conn()\ndf = pd.read_sql_query('SELECT * FROM case_results', conn)\nconn.close()\ndf.head()"),
    code("""judged = df[df['judge_score'].notna()]
disagree = judged[(judged['deterministic_pass'] == 1) & (judged['judge_score'] < 3.5)]
print('Judged cases:', len(judged))
print('Deterministic-pass but low judge score:', len(disagree))
disagree[['case_id', 'judge_score', 'judge_reason', 'output_text']].head(10)"""),
    md("### Judge Score Histogram"),
    code("px.histogram(judged, x='judge_score', nbins=10, title='Judge Score Distribution')"),
])

nb2 = make_nb([
    md("# 📐 02 — RAGAS & RAG Judge Experiments\n\nAnalyze faithfulness, answer relevancy and context precision across RAG cases."),
    code("import pandas as pd\nimport plotly.express as px\nfrom evalforge.db import get_conn\n\nconn = get_conn()\ndf = pd.read_sql_query(\"SELECT * FROM case_results WHERE ragas_faithfulness IS NOT NULL\", conn)\nconn.close()\ndf[['case_id', 'category', 'ragas_faithfulness', 'ragas_answer_relevancy', 'ragas_context_precision', 'passed']]"),
    code("""agg = df.groupby('category')[['ragas_faithfulness', 'ragas_answer_relevancy', 'ragas_context_precision']].mean().reset_index()
agg"""),
])

nb3 = make_nb([
    md("# 🚦 03 — Gate Threshold Tuning\n\nExplore how different pass-rate and latency thresholds affect Eval Gate decisions."),
    code("import pandas as pd\nfrom evalforge.db import get_conn\nfrom evalforge.gate import evaluate_gate\n\nconn = get_conn()\nruns = pd.read_sql_query('SELECT run_id, dataset_name, pass_rate, avg_latency_ms FROM runs ORDER BY id DESC', conn)\nconn.close()\nruns.head(10)"),
    code("""# Example: evaluate gate on the latest run against a custom threshold sweep
for run_id in runs['run_id'].head(3):
    res = evaluate_gate(run_id)
    print(run_id, '-> passed:', res['passed'], '| reasons:', res['reasons'])"""),
])

with open("notebooks/01_judge_calibration.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb1, f, indent=2, ensure_ascii=False)
with open("notebooks/02_ragas_experiments.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb2, f, indent=2, ensure_ascii=False)
with open("notebooks/03_gate_threshold_tuning.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb3, f, indent=2, ensure_ascii=False)

print("✅ Generated 3 notebooks in notebooks/")