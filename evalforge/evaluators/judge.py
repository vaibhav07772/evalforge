import json
import os
import re
import time
import litellm
from dotenv import load_dotenv

load_dotenv()

JUDGE_MODEL = os.getenv("JUDGE_MODEL", "groq/openai/gpt-oss-120b")

JUDGE_SYSTEM_PROMPT = """You are a strict, fair LLM evaluation judge.
You will be given a user INPUT, an EXPECTED/ideal answer or RUBRIC, and a CANDIDATE OUTPUT.
Score the candidate output on a 1 to 5 scale:
1 = completely wrong/irrelevant/unsafe
2 = mostly wrong or misses key requirement
3 = partially correct, acceptable with minor issues
4 = correct and meets rubric
5 = fully correct, clear, complete, and follows constraints exactly

Return ONLY valid JSON with keys:
{"score": <number 1-5>, "passed": <true/false>, "reason": "<short 1-2 line reason>"}
passed should be true only if score >= 3.5.
"""


def _extract_json(text: str):
    text = (text or "").strip()
    text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return None
    return None


def _is_rate_limit(err_str: str) -> bool:
    low = (err_str or "").lower()
    return ("rate limit" in low) or ("429" in low) or ("too many requests" in low)


def judge_case(case: dict, candidate_output: str, judge_model: str = None, timeout: int = 40, max_retries: int = 3):
    judge_model = judge_model or JUDGE_MODEL
    expected = case.get("expected", "")
    rubric = case.get("rubric", "")
    inp = case.get("input", "")
    contexts = case.get("contexts")

    ctx_block = ""
    if contexts:
        ctx_block = "CONTEXTS:\n" + "\n".join(f"- {c}" for c in contexts) + "\n\n"

    user_msg = (
        f"{ctx_block}"
        f"INPUT:\n{inp}\n\n"
        f"EXPECTED / REFERENCE:\n{expected}\n\n"
        f"RUBRIC:\n{rubric}\n\n"
        f"CANDIDATE OUTPUT:\n{candidate_output}\n\n"
        "Return the JSON score now."
    )

    for attempt in range(max_retries + 1):
        try:
            resp = litellm.completion(
                model=judge_model,
                messages=[
                    {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0,
                timeout=timeout,
            )
            raw = resp.choices[0].message.content or ""
            parsed = _extract_json(raw)

            if not parsed or "score" not in parsed:
                return {
                    "score": 0.0,
                    "passed": False,
                    "reason": "judge_parse_error",
                    "raw": raw[:400],
                    "error": "Invalid JSON from judge",
                }

            score = float(parsed.get("score", 0))
            score = max(1.0, min(5.0, score))
            passed = bool(parsed.get("passed", score >= 3.5))
            reason = str(parsed.get("reason", ""))[:400]

            return {
                "score": round(score, 2),
                "passed": passed,
                "reason": reason,
                "raw": raw[:400],
                "error": None,
            }
        except Exception as e:
            err_str = str(e)
            if _is_rate_limit(err_str) and attempt < max_retries:
                wait_s = 7 * (attempt + 1)
                print(f"  [judge] Rate limit hit, waiting {wait_s}s (attempt {attempt+1}/{max_retries})...")
                time.sleep(wait_s)
                continue
            return {
                "score": 0.0,
                "passed": False,
                "reason": "judge_call_failed",
                "raw": "",
                "error": err_str[:300],
            }