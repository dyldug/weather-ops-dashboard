"""Compare paired Trivy reports; fail closed on invalid input or scan errors."""

import json
import os
import sys
from collections import Counter
from pathlib import Path

RANK = {"UNKNOWN": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def findings(path):
    report = json.loads(Path(path).read_text())
    if not isinstance(report, dict) or report.get("SchemaVersion") != 2:
        raise ValueError("Expected a complete Trivy schema-v2 report")
    if not isinstance(report.get("Results"), list) or not report["Results"]:
        raise ValueError("Missing scan results; refusing an empty baseline")
    rows = {}
    for result in report["Results"]:
        for item in result.get("Vulnerabilities") or []:
            key = (result["Type"], item["PkgName"], item["VulnerabilityID"])
            severity = item["Severity"]
            if severity not in RANK:
                raise ValueError(f"Unrecognized severity: {severity}")
            previous = rows.get(key)
            # Keep the worst instance if a package occurs in multiple locations.
            if previous is None or RANK[severity] > RANK[previous["Severity"]]:
                rows[key] = item
            elif item.get("FixedVersion"):
                rows[key] = {**rows[key], "FixedVersion": item["FixedVersion"]}
    return rows


def violations(baseline, candidate):
    blocked = []
    for key, item in candidate.items():
        if RANK[item["Severity"]] < RANK["HIGH"]:
            continue
        previous = baseline.get(key)
        reasons = []
        if previous is None or RANK[item["Severity"]] > RANK[previous["Severity"]]:
            reasons.append("new or worsened HIGH/CRITICAL")
        if item.get("FixedVersion"):
            reasons.append("HIGH/CRITICAL with an available fix")
        if reasons:
            blocked.append((key, reasons))
    return blocked


def main():
    baseline, candidate = (findings(path) for path in sys.argv[1:3])
    blocked = violations(baseline, candidate)
    override = os.environ.get("SECURITY_OVERRIDE") == "true"
    reason = os.environ.get("OVERRIDE_REASON", "").strip()
    if override and not reason:
        raise ValueError("An override requires a reason")
    lines = ["## Image vulnerability comparison", ""]
    for label, rows in (("Published", baseline), ("Candidate", candidate)):
        counts = Counter(item["Severity"] for item in rows.values())
        lines.append(f"{label}: {dict(counts)}")
    lines += ["", f"Blocking findings: {len(blocked)}"]
    for key, reasons in blocked:
        lines.append(f"- {' / '.join(key)}: {', '.join(reasons)}")
    if override:
        # JSON-encode free text so it remains a single auditable log entry.
        lines += ["", f"MANUAL OVERRIDE: {json.dumps(reason)}"]
    summary = "\n".join(lines) + "\n"
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as output:
            output.write(summary)
    Path("reports/policy-summary.txt").write_text(summary)
    return 1 if blocked and not override else 0


if __name__ == "__main__":
    sys.exit(main())
