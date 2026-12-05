"""Assertion types for prompt test cases. Each check returns (passed, detail)."""
import json
import re


def _contains(output, value):
    return (value in output), f"output {'contains' if value in output else 'does not contain'} {value!r}"


def _not_contains(output, value):
    return (value not in output), f"output {'does not contain' if value not in output else 'contains'} {value!r}"


def _regex(output, value):
    m = re.search(value, output)
    return bool(m), f"pattern {value!r} {'matched' if m else 'did not match'}"


def _exact(output, value):
    return (output.strip() == value.strip()), "exact match" if output.strip() == value.strip() else f"expected {value.strip()!r}, got {output.strip()[:80]!r}"


def _json_valid(output, _value):
    start = output.find("{")
    end = output.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return False, "no JSON object found"
    try:
        json.loads(output[start:end + 1])
        return True, "valid JSON"
    except json.JSONDecodeError as e:
        return False, f"invalid JSON: {e}"


def _json_keys(output, value):
    """value: list of keys that must exist in the first JSON object."""
    ok, detail = _json_valid(output, None)
    if not ok:
        return False, detail
    obj = json.loads(output[output.find("{"):output.rfind("}") + 1])
    missing = [k for k in value if k not in obj]
    return (not missing), "all keys present" if not missing else f"missing keys: {missing}"


def _max_words(output, value):
    n = len(output.split())
    return (n <= value), f"{n} words (limit {value})"


TYPES = {
    "contains": _contains,
    "not_contains": _not_contains,
    "regex": _regex,
    "exact": _exact,
    "json_valid": _json_valid,
    "json_keys": _json_keys,
    "max_words": _max_words,
}


def check(output, spec):
    """spec: {"type": ..., "value": ...} (value optional for json_valid)."""
    t = spec["type"]
    if t not in TYPES:
        raise ValueError(f"unknown assertion type: {t}")
    return TYPES[t](output, spec.get("value"))
