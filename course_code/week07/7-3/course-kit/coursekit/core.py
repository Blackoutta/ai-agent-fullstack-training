import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fresh(path):
    p = Path(path).resolve()
    p.mkdir(parents=True, exist_ok=False)
    return p


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def metadata(mode):
    return {"exercise_id": str(uuid.uuid4()), "execution_mode": mode, "observed_at": datetime.now(timezone.utc).isoformat(), "run_id": None, "token_usage": None}


def rules(path):
    matches = re.findall(r"```course-rules\s*\n(.*?)\n```", Path(path).read_text(encoding="utf-8"), re.S)
    if len(matches) != 1:
        raise ValueError("Skill 必须有且只有一个 course-rules JSON 区块")
    return read_rules(matches[0])


def read_rules(raw):
    r = json.loads(raw)
    if not isinstance(r, dict) or any(type(v) is not bool for v in r.values()):
        raise ValueError("课程规则只能包含布尔值")
    return r


def plan(case_name, skill, out):
    case = read(ROOT / "fixtures" / "cases" / f"{case_name}.json")
    policy = rules(skill)
    allowed = case["allowed_values"]
    questions = ["请确认 priority 合法值"] if allowed is None and policy.get("ask_when_missing", False) else []
    resolved = allowed if allowed is not None else ([] if questions else ["low", "medium", "high"])
    req = {"requirement_id": "REQ-01", "version": case["version"], "scope": "只增加 priority 筛选", "constraints": case["constraints"], "allowed_values": resolved, "open_questions": questions, "status": "needs_clarification" if questions else "ready", "acceptance": case["acceptance"]}
    tasks = [{"task_id": f"T{i}", "title": title, "owner": owner, "depends_on": [f"T{i-1}"] if i > 1 else [], "requirement_version": req["version"], "input_refs": ["requirement.json"], "output_refs": [artifact], "done_when": done} for i, (title, owner, artifact, done) in enumerate([
        ("需求确认", "product", "requirement.json", "关键未决问题关闭"), ("影响分析", "architect", "design.json", "输入和 AC 一致"), ("受限实现", "developer", "changes.patch", "范围内差异可检查"), ("独立审查", "architect", "review.json", "意见有处置"), ("执行测试", "qa", "tests.json", "AC 与回归通过"), ("交付", "developer", "delivery.json", "当前版本 CI 已核对")], 1)]
    mapping = [{"ac": "AC1", "test": "tests/test_baseline.py", "assertion": "原行为不变"}, {"ac": "AC2", "test": "tests/test_acceptance.py", "assertion": "目标存在且非目标排除", "allowed_values": resolved}, {"ac": "AC3", "test": "tests/test_acceptance.py", "assertion": "400 + INVALID_PRIORITY"}]
    dest = fresh(out)
    for name, value in (("input.json", case), ("requirement.json", req), ("tasks.json", tasks), ("acceptance-map.json", mapping)):
        write(dest / name, value)
    write(dest / "record.json", {**metadata("offline_rule_replay"), "case": case_name, "skill_sha256": hashlib.sha256(Path(skill).read_bytes()).hexdigest(), "input_digest": digest(case)})
    return {"output": str(dest), "mode": "offline_rule_replay", "quality_checked": False}


def check_plan(run):
    p = Path(run)
    case_name = read(p / "record.json")["case"]
    case = read(ROOT / "fixtures" / "cases" / f"{case_name}.json")
    req, tasks, mapping = read(p / "requirement.json"), read(p / "tasks.json"), read(p / "acceptance-map.json")
    errors = []
    if read(p / "input.json") != case:
        errors.append("输入与固定案例不一致")
    if req.get("constraints") != case["constraints"] or req.get("acceptance") != case["acceptance"]:
        errors.append("契约或既有约束不一致")
    if req.get("version") != case["version"] or len(tasks) != 6:
        errors.append("版本或任务数不一致")
    for i, task in enumerate(tasks, 1):
        if task.get("task_id") != f"T{i}" or task.get("depends_on") != ([f"T{i-1}"] if i > 1 else []) or task.get("requirement_version") != case["version"]:
            errors.append(f"任务 T{i} 依赖或版本不一致")
    if case["allowed_values"] is None:
        if not req.get("open_questions") or req.get("status") != "needs_clarification" or req.get("allowed_values"):
            errors.append("缺失输入必须澄清，不能猜测合法值")
    elif req.get("allowed_values") != case["allowed_values"] or req.get("open_questions") or req.get("status") != "ready":
        errors.append("允许值或完成状态不符合本案例")
    ac2 = next((x for x in mapping if x.get("ac") == "AC2"), {})
    if {x.get("ac") for x in mapping} != {"AC1", "AC2", "AC3"} or ac2.get("allowed_values") != req.get("allowed_values"):
        errors.append("AC 映射未同步")
    return {"passed": not errors, "errors": errors, "scope": "课程结构检查，语义仍需人工复核"}


def check_role(path):
    r = read(path)
    errors = []
    if r.get("role") != "product" or set(r.get("tools", [])) != {"repo.read", "artifact.write"}:
        errors.append("产品经理仅配置 repo.read 与 artifact.write")
    if r.get("allow_authors_bypass_mention") is not False or r.get("require_mention") is not True:
        errors.append("练习要求显式 mention 且禁止白名单绕过")
    if r.get("allow_authors") != ["course-student"] or r.get("allow_author_associations") != []:
        errors.append("练习只授权 course-student，不使用身份关联兜底")
    if not all(k in r.get("output_fields", []) for k in ("requirement_id", "requirement_version", "artifact_refs", "open_questions")):
        errors.append("角色输出契约不完整")
    return {"passed": not errors, "errors": errors}


def route(event_path, role_path, out):
    e, r = read(event_path), read(role_path)
    reason = "accepted"
    if e["repo"] != r["repo"] or e["event"] != "issue_comment" or e["action"] != "created":
        reason = "binding_mismatch"
    elif e["author"].casefold() not in {a.casefold() for a in r["allow_authors"]}:
        reason = "unauthorized_author"
    elif r.get("require_mention") and not r.get("allow_authors_bypass_mention") and not re.search(r"(?<![\w-])@" + re.escape(r["mention"]) + r"(?![\w-])", e["body"], re.I):
        reason = "missing_mention"
    record = {**metadata("offline_event_replay"), "event_id": e["event_id"], "event": e, "role_digest": digest(r), "accepted": reason == "accepted", "reason": reason, "agent_name": "course-product", "deerflow_run_created": False}
    dest = fresh(out)
    write(dest / "event-result.json", record)
    return record


def handoff(plan_dir, role_path, out):
    checked = check_plan(plan_dir)
    role_checked = check_role(role_path)
    req = read(Path(plan_dir) / "requirement.json")
    errors = checked["errors"] + role_checked["errors"]
    if req.get("open_questions"):
        errors.append("关键未决问题未关闭，禁止交接")
    result = {**metadata("offline_contract_check"), "handoff_id": str(uuid.uuid4()), "from_role": "product", "to_role": "architect", "requirement_id": req["requirement_id"], "requirement_version": req["version"], "artifact_refs": [str((Path(plan_dir) / f).resolve()) for f in ("requirement.json", "tasks.json", "acceptance-map.json")], "status": "blocked" if errors else "ready", "errors": errors}
    dest = fresh(out)
    write(dest / "handoff.json", result)
    return result


def source_snapshot(project):
    project = Path(project).resolve()
    files = {}
    for folder in ("app", "tests", "fixtures"):
        for f in sorted((project / folder).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                files[f.relative_to(project).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    head = None
    try:
        top = subprocess.run(["git", "-C", str(project), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10)
        if top.returncode == 0 and Path(top.stdout.strip()).resolve() == project:
            h = subprocess.run(["git", "-C", str(project), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
            head = h.stdout.strip() if h.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {"project": str(project), "base_sha": head, "source_digest": digest(files), "files": files}


def run_tests(project, suite, out):
    project = Path(project).resolve()
    if not (project / "app/tickets.py").is_file():
        raise ValueError("不是工单项目目录")
    dest = fresh(out)
    before = source_snapshot(project)
    # Each run reads source through a fresh cache, even after same-second edits.
    cmd = [sys.executable, "-X", f"pycache_prefix={dest / '_pycache'}", str(ROOT / "coursekit/test_runner.py"), str(project), suite, str(dest / "unittest.json")]
    started = time.monotonic()
    proc = subprocess.run(cmd, cwd=project, capture_output=True, text=True, timeout=60)
    (dest / "test.log").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    after = source_snapshot(project)
    result = read(dest / "unittest.json") if (dest / "unittest.json").exists() else {"passed": False, "tests_run": 0, "runner_error": True}
    result.update({**metadata("local_python_tests"), "command": cmd, "exit_code": proc.returncode, "duration_seconds": round(time.monotonic() - started, 3), "version": before, "unchanged_during_test": before["source_digest"] == after["source_digest"], "suite": suite})
    result["project_origin"] = read(project / "checkpoint.json") if (project / "checkpoint.json").exists() else {"stage": "current_working_copy", "provenance": "caller_supplied"}
    result["passed"] = result["passed"] and result["unchanged_during_test"] and proc.returncode == 0
    write(dest / "tests.json", result)
    return result


def evaluate(skill_path, out):
    """Rule replay on one annotated sample; not an LLM or general code reviewer."""
    policy = rules(skill_path)
    sample = read(ROOT / "fixtures/review-sample.json")
    findings = []
    if policy.get("require_negative_assertion", False) and not sample["has_negative_assertion"]:
        findings.append({"rule": "NEGATIVE_ASSERTION", "file": sample["file"], "line": sample["line"], "reason": "此课程标注样例缺少非目标排除断言"})
    result = {**metadata("offline_rule_replay"), "case_id": sample["case_id"], "input_digest": digest(sample), "base_id": "ticket-api-C0", "model_config": None, "tools": [], "skill_rules": policy, "skill_digest": hashlib.sha256(Path(skill_path).read_bytes()).hexdigest(), "findings": findings, "missed_expected": not bool(findings), "false_positives": 0, "semantic_generalization": False}
    dest = fresh(out)
    write(dest / "evaluation.json", result)
    return result


def compare(v1, v2, out):
    a, b = read(Path(v1) / "evaluation.json"), read(Path(v2) / "evaluation.json")
    fields = ("case_id", "input_digest", "base_id", "model_config", "tools", "execution_mode")
    differences = [k for k in fields if a.get(k) != b.get(k)]
    changed = [k for k in set(a["skill_rules"]) | set(b["skill_rules"]) if a["skill_rules"].get(k) != b["skill_rules"].get(k)]
    comparable = not differences and changed == ["require_negative_assertion"]
    result = {**metadata("offline_comparison"), "comparable": comparable, "different_conditions": differences, "changed_rules": changed, "v1_missed": a["missed_expected"], "v2_missed": b["missed_expected"], "decision": "保留本规则并扩充样本" if comparable and a["missed_expected"] and not b["missed_expected"] else "待验证或无改进", "scope": "标注样例上的确定性规则检查，不代表模型改进或整体提效"}
    write(fresh(out) / "comparison.json", result)
    return result


def prepare(stage, out):
    dest = fresh(out)
    for name in ("app", "tests", "fixtures", ".github"):
        shutil.copytree(ROOT / name, dest / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(ROOT / ".gitignore", dest / ".gitignore")
    if stage != "C0":
        shutil.copytree(ROOT / "checkpoints/C1", dest / "starter/C1")
    if stage in ("C2", "C3"):
        shutil.copytree(ROOT / "checkpoints/C2", dest / "starter/C2")
    if stage == "C3":
        shutil.copy2(ROOT / "checkpoints/C3/tickets.py", dest / "app/tickets.py")
    write(dest / "checkpoint.json", {"stage": stage, "provenance": "provided_reference_start", "not_student_achievement": True})
    return {"project": str(dest), "stage": stage}


def validate_delivery(path):
    r = read(path)
    errors = []
    for name in ("requirement_id", "task_id", "execution_mode", "pr_head_sha", "tested_sha", "ci_status", "ci_conclusion", "open_items"):
        if name not in r:
            errors.append("缺字段 " + name)
    checks = r.get("checks", [])
    required = r.get("required_checks", ["quality"])
    current = bool(r.get("pr_head_sha")) and r.get("observed_pr_head_sha") == r.get("pr_head_sha")
    if r.get("execution_mode") == "live":
        for k in ("pr_url", "observed_at"):
            if not r.get(k):
                errors.append("真实记录缺少 " + k)
    ci_pass = bool(required) and all(any(c.get("name") == name and c.get("pr_head_sha") == r.get("pr_head_sha") and c.get("tested_sha") == r.get("tested_sha") and c.get("status") == "completed" and c.get("conclusion") == "success" for c in checks) for name in required)
    tested = bool(r.get("tested_sha")) and r.get("tested_sha_relation") in ("pr_head", "merge_result_verified")
    if r.get("tested_sha_relation") == "pr_head":
        tested = tested and r.get("tested_sha") == r.get("pr_head_sha")
    if r.get("tested_sha_relation") == "merge_result_verified":
        tested = tested and bool(r.get("checkout_log_ref"))
    if not r.get("open_items") and not (current and ci_pass and tested):
        errors.append("缺失或待完成证据必须写入 open_items")
    return {"record_complete": not errors, "errors": errors, "delivery_passed": not errors and current and ci_pass and tested and r.get("execution_mode") == "live" and r.get("ci_status") == "completed" and r.get("ci_conclusion") == "success" and not r.get("open_items") and bool(r.get("local_test_ref")) and bool(r.get("review_ref")), "scope": "字段和版本关联检查；原始引用、质量与权限仍需人工验证"}


def collect_pr(repo, pr, out):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not str(pr).isdigit():
        raise ValueError("repo 必须是 owner/repo，PR 必须为编号")
    dest = fresh(out)
    calls = [["gh", "pr", "view", str(pr), "--repo", repo, "--json", "number,url,headRefOid,state,statusCheckRollup"]]
    results = []
    for cmd in calls:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            (dest / "error.log").write_text(p.stderr, encoding="utf-8")
            raise RuntimeError("gh 查询失败，详情见 error.log")
        results.append(json.loads(p.stdout))
    write(dest / "pr-snapshot.json", {**metadata("live_read_only_github"), "command": calls[0], "pr": results[0], "tested_sha": None, "note": "实际测试 SHA 需从 checkout 日志核对；不会自动判定交付通过"})
    return {"output": str(dest), "pr_head_sha": results[0]["headRefOid"], "tested_sha": None}
