"""CLI:
  python src/cli.py run SUITE.jsonl --out report.json [--system-file prompt.md] [--model NAME] [--mock]
  python src/cli.py compare BASELINE.json NEW.json [--out report.md]
"""
import argparse
import json
import os
import sys

from runner import load_suite, run_suite, hf_generate, _summary
from compare import compare, render, load_report


def mock_generate(system, user, max_new_tokens):
    """Deterministic fake model for tests and CI smoke runs: echoes a fixed JSON answer."""
    return '{"answer": "mock response"}'


def main(argv=None):
    p = argparse.ArgumentParser(prog="prompt-regression")
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("run")
    pr.add_argument("suite")
    pr.add_argument("--out", required=True)
    pr.add_argument("--system-file")
    pr.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
    pr.add_argument("--mock", action="store_true", help="use the deterministic mock model (tests/CI smoke)")
    pc = sub.add_parser("compare")
    pc.add_argument("baseline")
    pc.add_argument("new")
    pc.add_argument("--out")
    args = p.parse_args(argv)

    if args.cmd == "run":
        rows = load_suite(args.suite)
        default_system = open(args.system_file, encoding="utf-8").read() if args.system_file else ""
        generate = mock_generate if args.mock else hf_generate(args.model)
        done = {}
        if os.path.exists(args.out):
            prev = load_report(args.out)
            done = {r["id"]: r for r in prev["results"]}
            if done:
                print(f"resuming: {len(done)} cases already done")
        def save(results):
            rep = {"results": results, "summary": _summary(results), "model": "mock" if args.mock else args.model}
            with open(args.out, "w", encoding="utf-8") as f:
                json.dump(rep, f, ensure_ascii=False, indent=2)
        report = run_suite(rows, generate, default_system, done=done, on_result=save)
        report["model"] = "mock" if args.mock else args.model
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        s = report["summary"]
        print(f"cases: {s['cases_all_pass']}/{s['cases']} all-pass; checks: {s['checks_pass']}/{s['checks']}")
        return 0
    else:
        cmp = compare(load_report(args.baseline), load_report(args.new))
        text = render(cmp)
        if args.out:
            open(args.out, "w", encoding="utf-8").write(text + "\n")
        print(text)
        return 1 if cmp["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
