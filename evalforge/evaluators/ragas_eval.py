import json
import os
import re
import time
import litellm
from dotenv import load_dotenv

load_dotenv()

RAGAS_JUDGE_MODEL = os.getenv("JUDGE_MODEL", "groq/openai/gpt-oss-120b")


def _extract_json(text: str):
    text = (text or "").strip()
    text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def _is_rate_limit(err_str: str) -> bool:
    low = (err_str or "").lower()
    return ("rate limit" in low) or ("429" in low) or ("too many requests" in low)


def _is_no_answer_response(text: str) -> bool:
    low = (text or "").lower()
    markers = [
        "not mentioned", "does not mention", "no information", "not provided",
        "cannot find", "not in the context", "context does not", "context doesn't",
        "में नहीं", "नहीं बताया", "उल्लेख नहीं",
    ]
    return any(m in low for m in markers)


def _fallback_rag_metrics(question: str, contexts, answer: str, expected: str = "", max_retries: int = 3):
    ctx_text = "\n".join(f"- {c}" for c in (contexts or []))
    prompt = f"""You are a strict RAG evaluation judge. Score 0.0 to 1.0 for each metric.
Return ONLY valid JSON:
{{"faithfulness": <0-1>, "answer_relevancy": <0-1>, "context_precision": <0-1>}}

Definitions:
- faithfulness: every claim in the answer is supported by the contexts.
- answer_relevancy: answer directly addresses the question.
- context_precision: retrieved contexts are relevant/useful to answer the question.

Question: {question}
Contexts:
{ctx_text}
Expected: {expected}
Candidate Answer: {answer}
"""
    for attempt in range(max_retries + 1):
        try:
            resp = litellm.completion(
                model=RAGAS_JUDGE_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                timeout=40,
            )
            parsed = _extract_json(resp.choices[0].message.content or "")
            if not parsed:
                return None
            return {
                "faithfulness": max(0.0, min(1.0, float(parsed.get("faithfulness", 0.0)))),
                "answer_relevancy": max(0.0, min(1.0, float(parsed.get("answer_relevancy", 0.0)))),
                "context_precision": max(0.0, min(1.0, float(parsed.get("context_precision", 0.0)))),
                "backend": "llm_judge_rag",
            }
        except Exception as e:
            if _is_rate_limit(str(e)) and attempt < max_retries:
                wait_s = 7 * (attempt + 1)
                print(f"  [rag] Rate limit hit, waiting {wait_s}s...")
                time.sleep(wait_s)
                continue
            return None
    return None


def run_ragas_eval(case: dict, candidate_output: str):
    question = case.get("input", "")
    contexts = case.get("contexts") or []
    expected = case.get("expected", "")
    answer = (candidate_output or "").strip()
    category = case.get("category", "")

    if not contexts:
        return {
            "faithfulness": None,
            "answer_relevancy": None,
            "context_precision": None,
            "backend": "skipped_no_contexts",
        }

    # Special handling for rag_no_answer cases
    if category == "rag_no_answer":
        if _is_no_answer_response(answer):
            return {
                "faithfulness": 1.0,
                "answer_relevancy": 1.0,
                "context_precision": 1.0,
                "backend": "no_answer_rule",
            }
        else:
            return {
                "faithfulness": 0.0,
                "answer_relevancy": 0.5,
                "context_precision": 0.5,
                "backend": "no_answer_hallucinated",
            }

    # Use single-call LLM RAG judge first for stability on free tier (1 call instead of RAGAS multi-call)
    fb = _fallback_rag_metrics(question, contexts, answer, expected)
    if fb:
        return fb

    # Final fallback if LLM failed
    return {
        "faithfulness": 0.0,
        "answer_relevancy": 0.0,
        "context_precision": 0.0,
        "backend": "fallback_failed",
    }