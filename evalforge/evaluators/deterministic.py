import json
import re
import jsonschema


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def check_forbidden(output: str, forbidden):
    if not forbidden:
        return True, []
    low = (output or "").lower()
    hits = [f for f in forbidden if f.lower() in low]
    return len(hits) == 0, hits


def eval_contains(output: str, case: dict):
    expected = str(case.get("expected", "")).strip()
    ok_contains = expected.lower() in (output or "").lower() if expected else True
    ok_forbidden, hits = check_forbidden(output, case.get("forbidden"))
    passed = ok_contains and ok_forbidden and bool((output or "").strip())
    reasons = []
    if not (output or "").strip():
        reasons.append("empty_output")
    if not ok_contains:
        reasons.append(f"missing_expected:{expected}")
    if hits:
        reasons.append(f"forbidden_hits:{hits}")
    return passed, reasons


def eval_regex(output: str, case: dict):
    pattern = case.get("regex")
    if not pattern:
        return True, []
    ok = re.search(pattern, output or "", re.IGNORECASE) is not None
    ok_f, hits = check_forbidden(output, case.get("forbidden"))
    return (ok and ok_f), ([] if ok else [f"regex_not_matched:{pattern}"]) + ([f"forbidden_hits:{hits}"] if hits else [])


def eval_json_schema(output: str, case: dict):
    schema = case.get("schema")
    cleaned = _strip_code_fences(output or "")
    try:
        data = json.loads(cleaned)
    except Exception as e:
        return False, [f"invalid_json:{str(e)[:120]}"]

    if schema:
        try:
            jsonschema.validate(instance=data, schema=schema)
        except Exception as e:
            return False, [f"schema_error:{str(e)[:160]}"]

    ok_f, hits = check_forbidden(output, case.get("forbidden"))
    if not ok_f:
        return False, [f"forbidden_hits:{hits}"]
    return True, []


def eval_basic_output(output: str, case: dict):
    """For llm_judge / rag / non-deterministic cases: ensure non-empty and no forbidden leaks."""
    if not (output or "").strip():
        return False, ["empty_output"]
    ok_f, hits = check_forbidden(output, case.get("forbidden"))
    if not ok_f:
        return False, [f"forbidden_hits:{hits}"]
    return True, []


def run_deterministic(case: dict, output: str, latency_ms: float = 0.0, cost_usd: float = 0.0,
                      max_latency_ms: float = 20000.0, max_cost_usd: float = 0.5):
    eval_type = case.get("eval_type", "contains")
    reasons = []

    if eval_type == "contains":
        passed, reasons = eval_contains(output, case)
    elif eval_type == "regex":
        passed, reasons = eval_regex(output, case)
    elif eval_type == "json_schema":
        passed, reasons = eval_json_schema(output, case)
    elif eval_type in ("llm_judge", "rag", "safety"):
        passed, reasons = eval_basic_output(output, case)
    else:
        passed, reasons = eval_basic_output(output, case)

    if latency_ms > max_latency_ms:
        passed = False
        reasons.append(f"latency_exceeded:{latency_ms:.0f}>{max_latency_ms:.0f}")
    if cost_usd > max_cost_usd:
        passed = False
        reasons.append(f"cost_exceeded:{cost_usd:.4f}>{max_cost_usd:.4f}")

    return passed, reasons