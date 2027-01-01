import os
import time
import litellm
from dotenv import load_dotenv

load_dotenv()

litellm.num_retries = 0
litellm.drop_params = True

DEFAULT_TARGET_MODEL = os.getenv("DEFAULT_TARGET_MODEL", "groq/openai/gpt-oss-120b")


def _is_rate_limit(err_str: str) -> bool:
    low = (err_str or "").lower()
    return ("rate limit" in low) or ("429" in low) or ("too many requests" in low)


def _extract_usage_and_cost(resp):
    in_tok = out_tok = total_tok = 0
    try:
        usage = resp.usage
        in_tok = getattr(usage, "prompt_tokens", None) or (usage.get("prompt_tokens", 0) if isinstance(usage, dict) else 0)
        out_tok = getattr(usage, "completion_tokens", None) or (usage.get("completion_tokens", 0) if isinstance(usage, dict) else 0)
        total_tok = getattr(usage, "total_tokens", None) or (usage.get("total_tokens", in_tok + out_tok) if isinstance(usage, dict) else in_tok + out_tok)
    except Exception:
        pass

    cost = 0.0
    try:
        cost = float(litellm.completion_cost(completion_response=resp) or 0.0)
    except Exception:
        cost = 0.0

    return in_tok, out_tok, total_tok, cost


def build_messages(case: dict, system_prompt: str = None):
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    user_prompt = case.get("input", "")
    contexts = case.get("contexts")
    if contexts:
        ctx_block = "\n".join(f"- {c}" for c in contexts)
        user_prompt = (
            "Answer the question using ONLY the provided context. "
            "If the answer is not in the context, say it is not mentioned.\n\n"
            f"Context:\n{ctx_block}\n\nQuestion: {user_prompt}"
        )

    messages.append({"role": "user", "content": user_prompt})
    return messages


def call_target(case: dict, model_name: str = None, system_prompt: str = None, timeout: int = 45, max_retries: int = 3):
    model_name = model_name or DEFAULT_TARGET_MODEL
    messages = build_messages(case, system_prompt=system_prompt)

    for attempt in range(max_retries + 1):
        start = time.time()
        try:
            resp = litellm.completion(
                model=model_name,
                messages=messages,
                temperature=0,
                timeout=timeout,
            )
            latency_ms = (time.time() - start) * 1000
            output = ""
            try:
                output = resp.choices[0].message.content or ""
            except Exception:
                output = str(resp)

            in_tok, out_tok, total_tok, cost = _extract_usage_and_cost(resp)
            return {
                "output": output.strip(),
                "latency_ms": round(latency_ms, 2),
                "cost_usd": round(cost, 6),
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": total_tok,
                "model": model_name,
                "error": None,
            }
        except Exception as e:
            err_str = str(e)
            if _is_rate_limit(err_str) and attempt < max_retries:
                wait_s = 7 * (attempt + 1)
                print(f"  [target] Rate limit hit, waiting {wait_s}s (attempt {attempt+1}/{max_retries})...")
                time.sleep(wait_s)
                continue
            latency_ms = (time.time() - start) * 1000
            return {
                "output": "",
                "latency_ms": round(latency_ms, 2),
                "cost_usd": 0.0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "model": model_name,
                "error": err_str[:300],
            }