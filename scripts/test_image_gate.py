"""Policy behavior, including regression detection and fail-closed reports."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from image_gate import findings, violations


def row(severity="HIGH", fixed=""):
    return {
        ("debian", "library", "CVE-example"): {
            "Severity": severity,
            "FixedVersion": fixed,
        }
    }


class GateTests(unittest.TestCase):
    def test_existing_unfixed_high_is_reported_without_blocking(self):
        self.assertEqual(violations(row(), row()), [])

    def test_new_high_blocks(self):
        self.assertTrue(violations({}, row()))

    def test_severity_increase_blocks(self):
        self.assertTrue(violations(row("MEDIUM"), row("HIGH")))

    def test_existing_fixable_high_blocks(self):
        self.assertTrue(violations(row(), row(fixed="2.0")))

    def test_resolved_finding_passes(self):
        self.assertEqual(violations(row(), {}), [])

    def test_new_medium_is_nonblocking(self):
        self.assertEqual(violations({}, row("MEDIUM")), [])

    def test_lower_total_does_not_hide_new_critical(self):
        baseline = {**row(), ("debian", "other", "CVE-old"): {"Severity": "HIGH"}}
        self.assertTrue(violations(baseline, row("CRITICAL")))

    def test_missing_scan_results_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps({"SchemaVersion": 2, "Results": []}))
            with self.assertRaises(ValueError):
                findings(path)


class OverrideTests(unittest.TestCase):
    def run_gate(self, override, reason, valid=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "reports").mkdir()
            baseline = {"SchemaVersion": 2, "Results": [{"Type": "debian"}]}
            candidate = {
                "SchemaVersion": 2,
                "Results": [
                    {
                        "Type": "debian",
                        "Vulnerabilities": [
                            {
                                "PkgName": "library",
                                "VulnerabilityID": "CVE-example",
                                "Severity": "CRITICAL",
                                "FixedVersion": "2.0",
                            }
                        ],
                    }
                ],
            }
            (root / "baseline.json").write_text(json.dumps(baseline))
            (root / "candidate.json").write_text(
                json.dumps(candidate) if valid else "not-json"
            )
            return subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("image_gate.py")),
                    "baseline.json",
                    "candidate.json",
                ],
                cwd=root,
                env={
                    **os.environ,
                    "SECURITY_OVERRIDE": override,
                    "OVERRIDE_REASON": reason,
                    "GITHUB_STEP_SUMMARY": "",
                },
                capture_output=True,
                text=True,
                check=False,
            )

    def test_findings_require_explicit_override_and_reason(self):
        self.assertNotEqual(self.run_gate("false", "").returncode, 0)
        self.assertNotEqual(self.run_gate("true", "   ").returncode, 0)
        result = self.run_gate("true", "Reviewed exception for local demo")
        self.assertEqual(result.returncode, 0)
        self.assertIn("MANUAL OVERRIDE", result.stdout)

    def test_override_cannot_bypass_corrupt_scan(self):
        self.assertNotEqual(
            self.run_gate("true", "Reviewed exception", valid=False).returncode, 0
        )


if __name__ == "__main__":
    unittest.main()
