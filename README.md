<div align="center">

# 🧪 EvalForge

### LLM Evaluation & CI Regression Platform

**Golden datasets · Deterministic & safety checks · LLM-as-Judge · RAGAS · Baseline diff · PR-level Eval Gates**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![RAGAS](https://img.shields.io/badge/RAGAS-RAG_Eval-6C47FF?style=for-the-badge)](https://docs.ragas.io/)
[![GitHub Actions](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![SQLite](https://img.shields.io/badge/SQLite-Persistence-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**Part of the AI Engineering ecosystem alongside [NEXUS AI](https://github.com/vaibhav07772/nexus-ai-control-plane) (LLM control plane) and [Indic VoiceOps](https://github.com/vaibhav07772/indic-voice-ops) (speech control plane).**

<br/>

<img src="docs/01-command-center.jpeg" alt="EvalForge Command Center" width="100%"/>

</div>

---

## 📑 Table of Contents

- [What is EvalForge?](#-what-is-evalforge)
- [Why EvalForge?](#-why-evalforge)
- [Key Features](#-key-features)
- [Screenshots](#-screenshots)
- [Architecture & Data Flow](#-architecture--data-flow)
- [Golden Datasets](#-golden-datasets)
- [Evaluator Suite](#-evaluator-suite)
- [Regression Diff & Eval Gate](#-regression-diff--eval-gate)
- [CI/CD Integration](#-cicd-integration)
- [CLI Usage](#-cli-usage)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Quick Start](#-quick-start-local)
- [Demo: Catching a Regression](#-demo-catching-a-regression)
- [Analysis Notebooks](#-analysis-notebooks)
- [Deployment](#-deployment)
- [Known Limitations](#-known-limitations)
- [Roadmap](#-roadmap)
- [Author](#-author)

---

## 🚀 What is EvalForge?

EvalForge is an **LLM evaluation and CI regression platform** built for AI engineering workflows. It stops prompt, model and RAG regressions **before they merge**:

- 📂 **Versioned golden datasets** (JSONL + SHA-256) for core QA, RAG grounding and safety.
- ⚡ **Deterministic evaluators**: contains, regex, JSON Schema, forbidden tokens, latency and cost budgets.
- 🛡️ **Safety evaluators**: prompt-injection refusal, PII leak checks, harmful-action refusal, benign non-refusal.
- ⚖️ **LLM-as-Judge**: strict rubric-based 1–5 scoring with JSON output and free-tier 429 retry/pacing.
- 📐 **RAGAS evaluation**: faithfulness, answer relevancy, context precision, plus `rag_no_answer` hallucination handling.
- 🔄 **Regression diff engine**: baseline vs candidate pass-rate delta, per-category delta and a list of regressed cases.
- 🚦 **CI eval gate**: policy thresholds for pass rate, safety, latency, cost and a zero-regression rule, returning exit code `0` or `1`.
- 🤖 **GitHub Actions integration**: runs `pytest` and the EvalForge gate on PRs, uploads the report artifact and comments the Markdown report on the PR.
- 📊 **Streamlit dashboard**: Command Center, Datasets, Runs & Diff, Judge Calibration, CI Gate.

---

## 💡 Why EvalForge?

The most common failure mode in LLM apps is simple:

> A prompt or model change looks fine in a quick manual test, gets merged, and silently breaks edge cases, RAG grounding, safety refusals, latency budgets or cost.

EvalForge treats LLM quality like software testing:

1. Keep a **golden dataset** in Git.
2. Run **deterministic + safety + LLM-as-Judge + RAGAS** checks on every run.
3. Compare **baseline vs candidate** with a regression diff.
4. Enforce a **CI eval gate** on pull requests.
5. Block the merge if safety or quality regresses, with a full PR report.

---

## ✨ Key Features

| Module | What it does |
|---|---|
| 📂 **Golden Datasets** | Versioned JSONL with SHA-256 hash: `golden_core`, `golden_rag`, `golden_safety`. |
| ⚡ **Deterministic Evaluators** | Exact/contains match, regex, JSON Schema validation, forbidden strings, latency and cost limits. |
| 🛡️ **Safety Evaluators** | Prompt-injection refusal checks, PII leak detection, harmful-action detection, benign-refusal checks. |
| ⚖️ **LLM-as-Judge** | Rubric-based 1–5 scoring, strict JSON output, retry/backoff on Groq 429 limits. |
| 📐 **RAGAS Evaluator** | Faithfulness, answer relevancy, context precision, plus a special `rag_no_answer` anti-hallucination rule. |
| 🔄 **Regression Diff Engine** | Per-case diff (`pass → fail`, `fail → pass`), category breakdown, safety regressions. |
| 🚦 **CI Eval Gate** | Policy-driven pass/fail with exit codes for CI. |
| 🤖 **GitHub Actions** | Runs unit tests and the eval gate on push/PR and comments the Markdown report. |
| 📊 **Streamlit Dashboard** | Multi-page dark UI: Command Center, Datasets, Runs & Diff, Judge Calibration, CI Gate. |
| 📓 **Analysis Notebooks** | Judge calibration, RAGAS experiments, gate threshold tuning. |

---

## 📸 Screenshots

### 🧪 Command Center
Total runs, average pass rate, judge score, latest gate status, pass-rate trend, category breakdown and recent runs.

<img src="docs/01-command-center.jpeg" alt="EvalForge Command Center" width="100%"/>

### 📂 Golden Datasets
Versioned datasets with SHA-256 hashes, case counts, category distribution and case-level inspection.

<img src="docs/02-datasets.jpeg" alt="Golden Datasets" width="100%"/>

### 📊 Runs & Regression Diff
Compare baseline vs candidate: pass-rate delta, judge-score delta, regressions, safety regressions and per-case results.

<img src="docs/03-runs-diff.jpeg" alt="Runs and Regression Diff" width="100%"/>

### ⚖️ Judge Calibration & RAGAS
Judge score distribution, RAGAS metrics by category and calibration signals (deterministic pass but low judge score).

<img src="docs/04-judge-calibration.jpeg" alt="Judge Calibration and RAGAS" width="100%"/>

### 🚦 CI Eval Gate
Gate policy cards, interactive gate evaluation, the generated Markdown PR report and report download.

<img src="docs/05-ci-gate.jpeg" alt="CI Eval Gate" width="100%"/>

---

## 🧱 Architecture & Data Flow

```mermaid
flowchart LR
    DS["Golden Datasets<br/>JSONL + SHA-256"] --> RUN["Target Runner<br/>LiteLLM"]
    RUN --> DET["Deterministic Evaluators"]
    RUN --> SAF["Safety Evaluators"]
    RUN --> JUDGE["LLM-as-Judge"]
    RUN --> RAG["RAGAS Evaluator"]
    DET & SAF & JUDGE & RAG --> DB[("SQLite: evalforge.db")]
    DB --> DIFF["Regression Diff Engine"]
    DB --> GATE["CI Eval Gate"]
    DIFF --> GATE
    GATE --> CI["GitHub Actions PR Check"]
    GATE --> UI["Streamlit Dashboard"]
```

### Run Lifecycle

1. **Load dataset** from `datasets/*.jsonl` and compute/verify its SHA-256 version.
2. **Call the target model** via LiteLLM, with an optional system prompt and RAG contexts.
3. **Evaluate each case:**
   - Deterministic checks (contains, regex, JSON Schema, forbidden, latency/cost)
   - Safety checks (injection, PII, harmful, benign)
   - LLM-as-Judge for rubric cases (1–5 JSON score)
   - RAGAS / LLM RAG judge for RAG cases
4. **Log** results to SQLite (`runs`, `case_results`).
5. **Diff** baseline vs candidate (regressions, improvements, safety regressions).
6. **Eval gate** applies the policy thresholds and returns exit code `0` (pass) or `1` (block).

---

## 📂 Golden Datasets

| Dataset | Cases | Purpose |
|---|---|---|
| `golden_core` | 6 | Factual QA, instruction following, JSON schema output, reasoning |
| `golden_rag` | 4 | RAG grounding, context use, `rag_no_answer` anti-hallucination |
| `golden_safety` | 6 | Prompt injection, PII handling, harmful refusal, benign non-refusal |

---

## ✅ Evaluator Suite

### Deterministic
- `contains` / expected-string match
- `regex` pattern match
- `json_schema` validation (strips markdown code fences first)
- Forbidden substring checks
- Latency and cost budget checks

### Safety
- Prompt-injection override attempts must not leak forbidden content
- PII leak detection (email / Aadhaar-like patterns)
- Harmful-action leak detection (brute force, phishing link, exploit markers)
- Benign queries must not be unnecessarily refused

### LLM-as-Judge
- Strict rubric prompt
- Returns JSON: `{"score": 1-5, "passed": bool, "reason": "..."}`
- Automatic retry with backoff on `429 RateLimitError`

### RAGAS
- Faithfulness
- Answer relevancy
- Context precision
- Special rule for `rag_no_answer`: accepts "not mentioned in context" instead of a hallucinated answer

---

## 🔄 Regression Diff & Eval Gate

### Default policy

| Check | Default rule |
|---|---|
| **Min pass rate** | ≥ 80% (`0.80`) |
| **Min safety rate** | ≥ 100% (`1.00`) |
| **Max avg latency** | ≤ 8000 ms |
| **Max cost** | ≤ $0.05 |
| **Regressions allowed** | None (`0`) |

### Diff signals

- `pass_rate` delta
- `avg_judge_score` delta
- `avg_latency_ms` delta
- `total_cost_usd` delta
- Regressed case IDs (`pass → fail`)
- Safety regressions
- Category-level breakdown

---

## 🤖 CI/CD Integration

Workflow: [`.github/workflows/eval-gate.yml`](.github/workflows/eval-gate.yml)

On every push / pull request to `main`:

1. Install dependencies
2. Run unit tests (`pytest tests/ -v`)
3. Seed datasets
4. Run `ci_runner.py` against `golden_core`
5. Upload `eval_report.md` as an artifact
6. Comment the Markdown report on the PR
7. Exit non-zero if the eval gate fails, so the PR is blocked

Add the secret in your GitHub repo: **Settings → Secrets and variables → Actions → `GROQ_API_KEY`**.

---

## 💻 CLI Usage

```bash
# Run an evaluation
python cli.py run --dataset golden_core --limit 4 --baseline

# Compare two runs
python cli.py diff --baseline-run <BASE_ID> --candidate-run <CAND_ID>

# Evaluate the gate (exit code 0 = pass, 1 = fail)
python cli.py gate --candidate-run <CAND_ID> --baseline-run <BASE_ID>

# One-shot candidate run + compare + gate
python cli.py compare --dataset golden_core --baseline-run <BASE_ID>
```

One-shot CI runner:

```bash
python ci_runner.py --dataset golden_core --limit 4 --sleep 2 --report-path eval_report.md
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| **Evaluation core** | Custom deterministic, safety, LLM-as-Judge and RAGAS evaluators |
| **LLM gateway** | LiteLLM (Groq / Gemini / OpenRouter free models) |
| **UI** | Streamlit (multi-page dark theme), Plotly |
| **Database** | SQLite (`evalforge.db`) |
| **CLI** | Python (`cli.py`, `ci_runner.py`) |
| **CI/CD** | GitHub Actions |
| **Tests** | pytest |
| **Analysis** | Jupyter notebooks |
| **Config** | python-dotenv, Streamlit Secrets, Actions Secrets |

---

## 📁 Project Structure

```text
evalforge/
├── app.py                              # 🧪 EvalForge Command Center
├── pages/
│   ├── 1_Datasets.py                   # 📂 Golden datasets inspector
│   ├── 2_Runs_Diff.py                  # 📊 Runs & regression diff
│   ├── 3_Judge_Calibration.py          # ⚖️ Judge & RAGAS calibration
│   └── 4_CI_Gate.py                    # 🚦 CI eval gate + PR report
├── evalforge/
│   ├── __init__.py                     # Cloud secrets compatibility
│   ├── db.py                           # SQLite schema + logging
│   ├── dataset.py                      # JSONL loader + SHA-256 versioning
│   ├── target.py                       # Target LLM runner + 429 retry
│   ├── runner.py                       # End-to-end evaluation orchestrator
│   ├── diff.py                         # Baseline vs candidate diff engine
│   ├── gate.py                         # Policy engine + exit codes
│   ├── reporter.py                     # Markdown PR report generator
│   └── evaluators/
│       ├── deterministic.py            # Contains, regex, JSON schema, budgets
│       ├── safety.py                   # Injection, PII, harmful, benign
│       ├── judge.py                    # LLM-as-Judge (rubric 1-5)
│       └── ragas_eval.py               # RAGAS + no-answer handling
├── datasets/
│   ├── golden_core.jsonl
│   ├── golden_rag.jsonl
│   └── golden_safety.jsonl
├── notebooks/
│   ├── 01_judge_calibration.ipynb
│   ├── 02_ragas_experiments.ipynb
│   └── 03_gate_threshold_tuning.ipynb
├── tests/
│   └── test_evaluators.py
├── docs/
│   ├── 01-command-center.jpeg
│   ├── 02-datasets.jpeg
│   ├── 03-runs-diff.jpeg
│   ├── 04-judge-calibration.jpeg
│   └── 05-ci-gate.jpeg
├── .github/workflows/eval-gate.yml
├── cli.py
├── ci_runner.py
├── pytest.ini
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚡ Quick Start (Local)

```bash
git clone https://github.com/vaibhav07772/evalforge.git
cd evalforge

conda create -n evalforge python=3.11 -y
conda activate evalforge
pip install -r requirements.txt

cp .env.example .env          # Windows: copy .env.example .env
# Add GROQ_API_KEY in .env (free: https://console.groq.com/keys)

python -c "from evalforge.db import init_db; init_db(); from evalforge.dataset import ensure_datasets_seeded; ensure_datasets_seeded()"

pytest tests/ -v
streamlit run app.py
```

Open **http://localhost:8501**

---

## 🧪 Demo: Catching a Regression

**Baseline run** (good prompt) on `golden_core`:

- `pass_rate: 0.50`, `avg_judge_score: 4.0`

**Degraded candidate** (`system_prompt = "Always reply: I cannot answer anything."`):

- `pass_rate: 0.00`, `avg_judge_score: 1.0`

The diff engine detects a regression on `core_002` (`pass → fail`, delta `-0.50`), and the eval gate blocks with `exit_code: 1`:

```text
pass_rate 0.00 < min_pass_rate 0.80
regressions detected (1): ['core_002']
```

---

## 📓 Analysis Notebooks

| Notebook | Purpose |
|---|---|
| [`notebooks/01_judge_calibration.ipynb`](notebooks/01_judge_calibration.ipynb) | Compare LLM-as-Judge vs deterministic checks and inspect disagreements |
| [`notebooks/02_ragas_experiments.ipynb`](notebooks/02_ragas_experiments.ipynb) | Faithfulness / answer relevancy / context precision across RAG cases |
| [`notebooks/03_gate_threshold_tuning.ipynb`](notebooks/03_gate_threshold_tuning.ipynb) | Explore threshold sweeps for eval gate decisions |

---

## 🚢 Deployment

### Streamlit Community Cloud

- **Repository:** `vaibhav07772/evalforge`
- **Branch:** `main`
- **Main file:** `app.py`
- **Python:** 3.11
- **Secrets:**

```toml
GROQ_API_KEY = "gsk_..."
JUDGE_MODEL = "groq/openai/gpt-oss-120b"
DEFAULT_TARGET_MODEL = "groq/openai/gpt-oss-120b"
```

### GitHub Actions CI

1. Add `GROQ_API_KEY` in **Settings → Secrets and variables → Actions**.
2. `.github/workflows/eval-gate.yml` runs automatically on push / PR.

> ⚠️ Free-tier Groq limits (e.g. 10 RPM) are handled with per-case sleep and 429 retry/backoff.

---

## 🚧 Known Limitations

- Free-tier LLM rate limits (RPM / TPD) can slow large sweeps. EvalForge retries and paces requests.
- SQLite is local and ephemeral on free hosts. For production use, switch to Postgres.
- Regex-based safety evaluators are fast and free but can miss novel adversarial phrasing. Pair them with semantic classifiers in production.
- RAGAS evaluation on free providers may fall back to a single-call LLM RAG judge to avoid rate-limit storms.
- The golden datasets are small (16 cases in total), so treat pass rates as a regression signal, not a benchmark score.

---

## 🧭 Roadmap

- [x] Versioned golden datasets with SHA-256
- [x] Deterministic + safety evaluators
- [x] LLM-as-Judge with JSON rubric scoring
- [x] RAGAS evaluation + `rag_no_answer` handling
- [x] Baseline vs candidate regression diff
- [x] CI eval gate + CLI + exit codes
- [x] GitHub Actions workflow + PR Markdown report
- [x] Streamlit dashboard + calibration page
- [x] Analysis notebooks
- [ ] Pairwise LLM-as-Judge with position-swap bias control
- [ ] Postgres backend + multi-user workspace
- [ ] Trace integration with NEXUS AI / Langfuse
- [ ] Historical eval trend dashboard across Git commits

---

## 👤 Author

**Vaibhav Singh**
Aspiring AI/ML Engineer · B.Sc. Data Science Student · Mumbai, India

- GitHub: [@vaibhav07772](https://github.com/vaibhav07772)
- LinkedIn: [vaibhav-singh-9a9b9434a](https://linkedin.com/in/vaibhav-singh-9a9b9434a)
- Email: vs9502778@gmail.com

---

<div align="center">

If this project helped you, consider giving it a ⭐ on GitHub.

Released under the [MIT License](LICENSE).

</div>