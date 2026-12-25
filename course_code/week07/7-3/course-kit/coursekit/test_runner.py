"""Run in the selected project; preserve actual unittest output and result."""
import json
import sys
import unittest
from pathlib import Path

project, suite_name, result_path = sys.argv[1:]
sys.path.insert(0, project)
pattern = {"baseline": "test_baseline.py", "acceptance": "test_acceptance.py", "all": "test_*.py"}[suite_name]
suite = unittest.defaultTestLoader.discover(str(Path(project) / "tests"), pattern=pattern)
result = unittest.TextTestRunner(verbosity=2).run(suite)
record = {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped), "passed": result.wasSuccessful() and result.testsRun > 0 and not result.skipped}
Path(result_path).write_text(json.dumps(record, indent=2), encoding="utf-8")
sys.exit(0 if record["passed"] else 1)
