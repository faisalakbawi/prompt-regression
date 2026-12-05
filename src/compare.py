"""Compare two run reports (baseline vs new) and find regressions and improvements."""
import json


def _case_score(result):
    return result["passed"] / result["total"] if result["total"] else 0.0


def compare(baseline, new):
    """Both args are report dicts. Returns {"regressions": [...], "improvements": [...], "unchanged": int}."""
    base_by_id = {r["id"]: r for r in baseline["results"]}
    regressions, improvements, unchanged = [], [], 0
    for r in new["results"]:
        b = base_by_id.get(r["id"])
        if b is None:
            continue  # new case, nothing to compare
        s_new, s_base = _case_score(r), _case_score(b)
        if s_new < s_base:
            regressions.append({"id": r["id"], "base": f"{b['passed']}/{b['total']}", "new": f"{r['passed']}/{r['total']}"})
        elif s_new > s_base:
            improvements.append({"id": r["id"], "base": f"{b['passed']}/{b['total']}", "new": f"{r['passed']}/{r['total']}"})
        else:
            unchanged += 1
    return {"regressions": regressions, "improvements": improvements, "unchanged": unchanged}


def render(cmp):
    lines = ["## Prompt regression report", ""]
    if cmp["regressions"]:
        lines.append(f"### Regressions ({len(cmp['regressions'])})")
        for r in cmp["regressions"]:
            lines.append(f"- {r['id']}: {r['base']} -> {r['new']}")
    else:
        lines.append("No regressions.")
    if cmp["improvements"]:
        lines.append(f"\n### Improvements ({len(cmp['improvements'])})")
        for r in cmp["improvements"]:
            lines.append(f"- {r['id']}: {r['base']} -> {r['new']}")
    lines.append(f"\nUnchanged: {cmp['unchanged']}")
    return "\n".join(lines)


def load_report(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
