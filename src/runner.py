"""Run a prompt test suite against a text-generation model.

A suite is a JSONL file; each row:
  {"id": str, "input": str, "system": str (optional),
   "max_new_tokens": int (optional, default 128),
   "assert": [{"type": ..., "value": ...}, ...]}
The --system-file CLI option supplies a default system prompt for rows without one.
"""
import json
import time

from assertions import check


def load_suite(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def run_suite(rows, generate, default_system="", done=None, on_result=None):
    """generate(system, input, max_new_tokens) -> output text. Returns a report dict.
    done: ids to skip (already-run results, passed through). on_result(result) called after each new case."""
    results = list(done.values()) if done else []
    skip = set(done) if done else set()
    for row in rows:
        if row.get("id", "?") in skip:
            continue
        system = row.get("system", default_system)
        max_new = row.get("max_new_tokens", 128)
        t0 = time.time()
        output = generate(system, row["input"], max_new)
        latency = time.time() - t0
        checks = []
        for spec in row.get("assert", []):
            passed, detail = check(output, spec)
            checks.append({"type": spec["type"], "value": spec.get("value"), "pass": passed, "detail": detail})
        n_pass = sum(c["pass"] for c in checks)
        results.append({
            "id": row.get("id", "?"), "input": row["input"], "output": output,
            "latency_s": round(latency, 2),
            "checks": checks, "passed": n_pass, "total": len(checks),
        })
        if on_result:
            on_result(results)
    total_cases = len(results)
    full = sum(1 for r in results if r["total"] > 0 and r["passed"] == r["total"])
    total_checks = sum(r["total"] for r in results)
    passed_checks = sum(r["passed"] for r in results)
    return {"results": results, "summary": _summary(results)}


def _summary(results):
    total_cases = len(results)
    full = sum(1 for r in results if r["total"] > 0 and r["passed"] == r["total"])
    total_checks = sum(r["total"] for r in results)
    passed_checks = sum(r["passed"] for r in results)
    return {"cases": total_cases, "cases_all_pass": full,
            "checks": total_checks, "checks_pass": passed_checks}


def hf_generate(model_name="Qwen/Qwen2.5-0.5B-Instruct"):
    """Build a generate() backed by a local Hugging Face model, greedy decoding, CPU."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name, dtype=torch.bfloat16)
    model.eval()

    def generate(system, user, max_new_tokens):
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": user})
        text = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        ids = tok(text, return_tensors="pt").input_ids
        with torch.no_grad():
            out = model.generate(ids, max_new_tokens=max_new_tokens, do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        return tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)

    return generate
