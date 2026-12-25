#!/usr/bin/env python3
"""Course CLI. This is not the DeerFlow CLI."""
import argparse
import json
import sys
import subprocess
from pathlib import Path
from coursekit import core


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    p = sub.add_parser("prepare"); p.add_argument("--stage", choices=["C0", "C1", "C2", "C3"], required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("plan"); p.add_argument("--case", choices=["complete", "missing", "change"], required=True); p.add_argument("--skill", default=str(core.ROOT / "skills/requirements/SKILL.md")); p.add_argument("--out", required=True)
    p = sub.add_parser("check-plan"); p.add_argument("--run", required=True)
    p = sub.add_parser("check-role"); p.add_argument("--role", default=str(core.ROOT / "roles/product.json"))
    p = sub.add_parser("route"); p.add_argument("--event", required=True); p.add_argument("--role", default=str(core.ROOT / "roles/product.json")); p.add_argument("--out", required=True)
    p = sub.add_parser("handoff"); p.add_argument("--plan", required=True); p.add_argument("--role", default=str(core.ROOT / "roles/product.json")); p.add_argument("--out", required=True)
    p = sub.add_parser("test"); p.add_argument("--project", default=str(core.ROOT)); p.add_argument("--suite", choices=["baseline", "acceptance", "all"], default="all"); p.add_argument("--out", required=True)
    p = sub.add_parser("snapshot"); p.add_argument("--project", default=str(core.ROOT)); p.add_argument("--out", required=True)
    p = sub.add_parser("evaluate"); p.add_argument("--skill", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("compare"); p.add_argument("--v1", required=True); p.add_argument("--v2", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("validate-delivery"); p.add_argument("--record", required=True)
    p = sub.add_parser("collect-pr"); p.add_argument("--repo", required=True); p.add_argument("--pr", type=int, required=True); p.add_argument("--out", required=True)
    a = parser.parse_args()
    c = a.command
    if c == "doctor":
        r = {"ready": sys.version_info >= (3, 10), "python": sys.version.split()[0], "offline_dependencies": "Python 标准库", "llm_required": False, "live_integrations_verified": False}
    elif c == "prepare": r = core.prepare(a.stage, a.out)
    elif c == "plan": r = core.plan(a.case, a.skill, a.out)
    elif c == "check-plan": r = core.check_plan(a.run)
    elif c == "check-role": r = core.check_role(a.role)
    elif c == "route": r = core.route(a.event, a.role, a.out)
    elif c == "handoff": r = core.handoff(a.plan, a.role, a.out)
    elif c == "test": r = core.run_tests(a.project, a.suite, a.out)
    elif c == "snapshot":
        r = core.source_snapshot(a.project); core.write(core.fresh(a.out) / "snapshot.json", r)
    elif c == "evaluate": r = core.evaluate(a.skill, a.out)
    elif c == "compare": r = core.compare(a.v1, a.v2, a.out)
    elif c == "validate-delivery": r = core.validate_delivery(a.record)
    elif c == "collect-pr": r = core.collect_pr(a.repo, a.pr, a.out)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if r.get("passed") is False or r.get("ready") is False or r.get("comparable") is False or r.get("record_complete") is False or r.get("status") == "blocked":
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.TimeoutExpired) as e:
        print(json.dumps({"error": str(e), "kind": type(e).__name__}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
