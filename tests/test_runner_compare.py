import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from runner import load_suite, run_suite
from compare import compare, render

SUITE = [
    {"id": "a", "input": "q1", "assert": [{"type": "contains", "value": "mock"}]},
    {"id": "b", "input": "q2", "assert": [{"type": "json_keys", "value": ["answer"]}]},
]

def gen(system, user, max_new): return '{"answer": "mock response"}'

def test_run_suite():
    rep = run_suite(SUITE, gen, "sys")
    assert rep["summary"]["cases_all_pass"] == 2 and rep["summary"]["checks_pass"] == 2
    assert all("latency_s" in r for r in rep["results"])

def test_compare_detects_regression_and_improvement():
    base = run_suite(SUITE, gen)
    def worse(system, user, max_new):
        return "no json here" if user == "q2" else gen(system, user, max_new)
    new = run_suite(SUITE, worse)
    cmp = compare(base, new)
    assert [r["id"] for r in cmp["regressions"]] == ["b"] and cmp["unchanged"] == 1
    text = render(cmp)
    assert "Regressions (1)" in text and "b:" in text

def test_compare_equal_reports_no_regressions():
    base = run_suite(SUITE, gen)
    cmp = compare(base, run_suite(SUITE, gen))
    assert cmp["regressions"] == [] and cmp["unchanged"] == 2
