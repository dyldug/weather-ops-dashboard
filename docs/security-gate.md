# Image security gate

CI builds and scans backend and frontend images for both AMD64 and ARM64. Each candidate uses refreshed base images and OS packages, then is compared with the published `latest` image of the same architecture. Both scans use one downloaded Trivy vulnerability database, frozen for that comparison. Trivy 0.77.0 is pinned by container digest.

The gate blocks new or severity-increased HIGH/CRITICAL findings and any candidate HIGH/CRITICAL finding with an available fix. Existing unfixed findings remain visible in full JSON reports; they are not suppressed. Lower total finding counts alone do not prove safety. MEDIUM/LOW/UNKNOWN findings are reported but do not block this initial policy. Results apply to known vulnerabilities, not all possible security risks.

Each selected architecture is exported to a Docker archive before scanning, avoiding partially pulled multiarchitecture-index export errors. The scanner reads these archives without Docker-socket access. Only the exact scanned images are uploaded as temporary workflow artifacts and then published: there is no post-scan rebuild. Commit and latest multiarchitecture tags are promoted only after all four candidates, backend tests/migrations, and frontend checks pass. Updating latest does not update existing Kubernetes Pods.

A failed build, scan, database download, baseline pull, or invalid report fails closed. The existing public GHCR latest images are required as baselines; an unavailable baseline is not treated as clean. Reports include baseline digest and candidate image ID. Image artifacts expire after one day; reports after fourteen days.

## Exceptional override

On main, run CI manually from Actions → CI → Run workflow. Enable `security_override` and enter a non-empty `override_reason`. This overrides vulnerability-policy findings only, not build/test/scanner/infrastructure errors. The reason and finding list are retained in the job summary and report artifact. Commit-message text and `git push --force` never bypass the gate.

Workflow dispatch on other branches cannot override or publish. Branch protection must require CI checks to block merging; Actions cannot reject an already-completed Git push. No repository protection settings were changed automatically.

## Local comparison

Scan the current and candidate images with the same Trivy database, using JSON output. From the repository root:

```sh
mkdir -p reports
trivy image --download-db-only
trivy image --skip-db-update --scanners vuln --format json --output reports/baseline.json CURRENT_IMAGE
trivy image --skip-db-update --scanners vuln --format json --output reports/candidate.json CANDIDATE_IMAGE
python3 scripts/image_gate.py reports/baseline.json reports/candidate.json
```

This gate adds image vulnerability scans. It does not add a secret scan or a penetration test. Credentials must still stay out of Git.
