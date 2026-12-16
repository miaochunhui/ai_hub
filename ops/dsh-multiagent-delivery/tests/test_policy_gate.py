import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from policy_gate import SCHEMA, evaluate  # noqa: E402

FIXTURE = ROOT / "fixtures" / "synthetic_manifest.json"


def manifest():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class PolicyGateTests(unittest.TestCase):
    def assert_fail(self, m, check_name):
        result = evaluate(m)
        self.assertEqual(result["verdict"], "FAIL")
        names = {c["name"] for c in result["checks"] if not c["ok"]}
        self.assertIn(check_name, names)
        return result

    def test_synthetic_manifest_passes(self):
        result = evaluate(manifest())
        self.assertEqual(result["verdict"], "PASS", result["checks"])
        self.assertEqual(result["failed"], 0)
        self.assertGreater(result["checks_total"], 20)

    def test_schema_mismatch_fails(self):
        m = manifest()
        m["schema"] = SCHEMA + ".other"
        self.assert_fail(m, "schema")

    def test_adaptive_run_cannot_fan_out(self):
        m = manifest()
        m["arms"]["adaptive"][0]["scheduler_tasks"] = 1
        self.assert_fail(m, "adaptive-a.adaptive_no_fanout")

    def test_adaptive_run_cannot_poll(self):
        m = manifest()
        m["arms"]["adaptive"][0]["root_poll_calls"] = 2
        self.assert_fail(m, "adaptive-a.adaptive_no_polling")

    def test_adaptive_run_cannot_block_on_agent(self):
        m = manifest()
        m["arms"]["adaptive"][0]["root_wait_agent_calls"] = 1
        self.assert_fail(m, "adaptive-a.adaptive_no_blocking_wait")

    def test_fixed_fanout_must_reach_target(self):
        m = manifest()
        m["arms"]["fixed_fanout"][0]["scheduler_tasks"] = 15
        self.assert_fail(m, "fixed-16.fixed_fanout_at_least_target")

    def test_token_check_must_be_complete(self):
        m = manifest()
        m["arms"]["adaptive"][0]["tokens_found"] = 15
        self.assert_fail(m, "adaptive-a.tokens")

    def test_retry_is_not_allowed(self):
        m = manifest()
        m["arms"]["adaptive"][0]["retries"] = 1
        self.assert_fail(m, "adaptive-a.retries_zero")

    def test_incomplete_turn_fails(self):
        m = manifest()
        m["arms"]["adaptive"][0]["completed"] = False
        self.assert_fail(m, "adaptive-a.completed")

    def test_adaptive_wall_regression_fails(self):
        m = manifest()
        m["arms"]["adaptive"][0]["wall_seconds"] = 20.0
        m["arms"]["adaptive"][1]["wall_seconds"] = 20.0
        self.assert_fail(m, "adaptive_mean_wall_advantage")

    def test_missing_required_observability_field_fails(self):
        m = manifest()
        m["observability"].remove("root_poll_calls")
        self.assert_fail(m, "observability_fields")

    def test_run_missing_field_fails(self):
        m = manifest()
        del m["arms"]["adaptive"][0]["root_step_seconds"]
        self.assert_fail(m, "adaptive-a.required_fields")


if __name__ == "__main__":
    unittest.main()
