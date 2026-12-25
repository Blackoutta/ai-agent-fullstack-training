"""Infrastructure and negative controls. Separate from student API tests."""
import copy
import json
import shutil
import tempfile
import unittest
import os
from pathlib import Path
from coursekit import core


class CourseKitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)

    def skill(self, key, value, name="rule"):
        path = self.tmp / (name + ".md")
        path.write_text('```course-rules\n' + json.dumps({key: value}) + '\n```\n')
        return path

    def role(self):
        return core.ROOT / "checkpoints/C2/product.json"

    def test_plan_missing_rule_fails_then_fix_passes(self):
        for value in (False, True):
            out = self.tmp / str(value)
            core.plan("missing", self.skill("ask_when_missing", value), out)
            self.assertEqual(core.check_plan(out)["passed"], value)

    def test_complete_and_change_keep_contract(self):
        for case, version, allowed in (("complete", 1, 3), ("change", 2, 4)):
            out = self.tmp / case
            core.plan(case, self.skill("ask_when_missing", True), out)
            self.assertTrue(core.check_plan(out)["passed"])
            req = core.read(out / "requirement.json")
            self.assertEqual(req["version"], version)
            self.assertEqual(len(req["allowed_values"]), allowed)

    def test_plan_detects_stale_task_version(self):
        out = self.tmp / "plan"
        core.plan("change", self.skill("ask_when_missing", True), out)
        tasks = core.read(out / "tasks.json"); tasks[2]["requirement_version"] = 1
        core.write(out / "tasks.json", tasks)
        self.assertFalse(core.check_plan(out)["passed"])

    def test_missing_plan_cannot_handoff(self):
        p = self.tmp / "plan"
        core.plan("missing", self.skill("ask_when_missing", True), p)
        self.assertEqual(core.handoff(p, self.role(), self.tmp / "handoff")["status"], "blocked")

    def test_role_starter_is_incomplete_reference_passes(self):
        self.assertFalse(core.check_role(core.ROOT / "roles/product.json")["passed"])
        self.assertTrue(core.check_role(self.role())["passed"])

    def test_three_event_cases(self):
        for case, accepted in (("allowed", True), ("missing-mention", False), ("unauthorized", False)):
            r = core.route(core.ROOT / f"fixtures/github/{case}.json", self.role(), self.tmp / case)
            self.assertEqual(r["accepted"], accepted)
            self.assertIsNone(r["run_id"])
            self.assertFalse(r["deerflow_run_created"])

    def test_mention_boundary(self):
        e = core.read(core.ROOT / "fixtures/github/allowed.json")
        e["body"] = "@course-factory-bot-extra do task"
        f = self.tmp / "event.json"; core.write(f, e)
        self.assertFalse(core.route(f, self.role(), self.tmp / "event")["accepted"])

    def test_existing_output_not_overwritten(self):
        core.fresh(self.tmp / "run")
        with self.assertRaises(FileExistsError):
            core.fresh(self.tmp / "run")

    def test_source_digest_tracks_real_code(self):
        core.prepare("C0", self.tmp / "p")
        a = core.source_snapshot(self.tmp / "p")
        with (self.tmp / "p/app/tickets.py").open("a") as f:
            f.write("\n# changed\n")
        self.assertNotEqual(a["source_digest"], core.source_snapshot(self.tmp / "p")["source_digest"])

    def test_api_baseline_and_answer(self):
        core.prepare("C0", self.tmp / "p")
        self.assertTrue(core.run_tests(self.tmp / "p", "baseline", self.tmp / "base")["passed"])
        self.assertFalse(core.run_tests(self.tmp / "p", "acceptance", self.tmp / "red")["passed"])
        shutil.copy2(core.ROOT / "checkpoints/C3/tickets.py", self.tmp / "p/app/tickets.py")
        r = core.run_tests(self.tmp / "p", "all", self.tmp / "green")
        self.assertTrue(r["passed"])
        self.assertEqual(r["tests_run"], 12)

    def test_same_size_same_timestamp_edit_reads_new_code(self):
        core.prepare("C3", self.tmp / "p")
        code = self.tmp / "p/app/tickets.py"
        stamp = code.stat().st_mtime
        self.assertTrue(core.run_tests(self.tmp / "p", "all", self.tmp / "first")["passed"])
        code.write_text(code.read_text().replace("INVALID_PRIORITY", "INVALID_PRIORITX"))
        os.utime(code, (stamp, stamp))
        self.assertFalse(core.run_tests(self.tmp / "p", "all", self.tmp / "second")["passed"])

    def test_comparison_rejects_changed_conditions(self):
        core.evaluate(self.skill("require_negative_assertion", False, "v1"), self.tmp / "a")
        core.evaluate(self.skill("require_negative_assertion", True, "v2"), self.tmp / "b")
        b = core.read(self.tmp / "b/evaluation.json"); b["input_digest"] = "different"
        core.write(self.tmp / "b/evaluation.json", b)
        self.assertFalse(core.compare(self.tmp / "a", self.tmp / "b", self.tmp / "cmp")["comparable"])

    def test_rule_comparison_preserves_scope(self):
        core.evaluate(self.skill("require_negative_assertion", False, "v1"), self.tmp / "a")
        core.evaluate(self.skill("require_negative_assertion", True, "v2"), self.tmp / "b")
        c = core.compare(self.tmp / "a", self.tmp / "b", self.tmp / "cmp")
        self.assertTrue(c["comparable"])
        self.assertTrue(c["v1_missed"])
        self.assertFalse(c["v2_missed"])

    def complete_delivery(self):
        r = core.read(core.ROOT / "templates/delivery.json")
        r.update(execution_mode="live", pr_url="https://github.com/example/example/pull/1", pr_head_sha="A", observed_pr_head_sha="A", tested_sha="A", tested_sha_relation="pr_head", ci_status="completed", ci_conclusion="success", observed_at="synthetic-test", review_ref="review.json", local_test_ref="test.json", open_items=[], checks=[{"name":"quality","pr_head_sha":"A","tested_sha":"A","status":"completed","conclusion":"success"}])
        return r

    def delivery_result(self, r):
        f = self.tmp / "d.json"; core.write(f, r)
        return core.validate_delivery(f)

    def test_pending_is_not_delivery_pass(self):
        r = core.read(core.ROOT / "templates/delivery.json")
        result = self.delivery_result(r)
        self.assertTrue(result["record_complete"])
        self.assertFalse(result["delivery_passed"])

    def test_current_head_and_tested_sha_required(self):
        r = self.complete_delivery()
        self.assertTrue(self.delivery_result(r)["delivery_passed"])
        r["observed_pr_head_sha"] = "B"
        self.assertFalse(self.delivery_result(r)["delivery_passed"])

    def test_skipped_is_not_success(self):
        r = self.complete_delivery(); r["checks"][0]["conclusion"] = "skipped"
        self.assertFalse(self.delivery_result(r)["delivery_passed"])

    def test_merge_result_requires_checkout_evidence(self):
        r = self.complete_delivery()
        r.update(tested_sha="M", tested_sha_relation="merge_result_verified")
        r["checks"][0]["tested_sha"] = "M"
        self.assertFalse(self.delivery_result(r)["delivery_passed"])
        r["checkout_log_ref"] = "checkout.log"
        self.assertTrue(self.delivery_result(r)["delivery_passed"])

    def test_offline_record_never_delivery_pass(self):
        r = self.complete_delivery(); r["execution_mode"] = "replay"
        self.assertFalse(self.delivery_result(r)["delivery_passed"])
