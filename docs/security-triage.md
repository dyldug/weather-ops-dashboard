# Security triage draft - 14 December 2026

Scope: ARM64 application images, Git history, and pinned application dependencies. This is a vulnerability triage, not a penetration test.

## Evidence and changes

- Gitleaks scanned 41 commits across local branches with full redaction: no secrets detected. This is not proof that no secrets ever existed.
- The previous dependency audits reported no known Python/npm findings. These results are point-in-time, and independent of OS image findings.
- Inspected image digest `sha256:4c716f8e4662bbe786ce52dc76480d3bc052fc480ffba00285ee34944688b058`: application urllib3 is 2.8.0; pip 26.2.2 vendors urllib3 2.7.0, msgpack 1.1.2 and a setuptools inventory entry. No standalone msgpack or setuptools distribution was installed.
- Runtime no longer retains pip. Dependencies still install during the build; CI installs its own development tools. Do not install new packages into a running production container.
- Both final image stages refresh OS packages. Publishing explicitly pulls base images. The temporary security-scans publishing exception is removed; only main publishes.

## Scan comparison

| Image    | Before                                     | After                                      |
| -------- | ------------------------------------------ | ------------------------------------------ |
| backend  | HIGH: 61, LOW: 90, MEDIUM: 89, UNKNOWN: 16 | HIGH: 47, LOW: 68, MEDIUM: 59, UNKNOWN: 16 |
| frontend | HIGH: 3, MEDIUM: 1                         | No findings                                |

## Remaining risk

The Debian runtime still has OS advisories, including high severity entries without fixed versions in the configured repository. The application runs as a non-root user; it does not deliberately expose mount, login, or package-manager functionality. That reduces some attack paths but does not prove each advisory is unreachable. No blanket allowlist or severity suppression was added. Reassess on base-image updates and before public hosting. Scan the AMD64 variant separately before deployment there.

The frontend has shared unauthenticated favorites. This is intentional for a local demo; public hosting requires abuse controls, access decisions, TLS, and a separate threat review. Kubernetes Secrets are not automatically encrypted merely because they are Secrets. Monitoring history is ephemeral.

## Reproduce

```sh
gitleaks git --redact=100 --log-opts="--all" .
docker build --pull -f backend/Dockerfile -t weather-security-backend:review .
docker build --pull -f Dockerfile.frontend -t weather-security-frontend:review .
trivy image --scanners vuln weather-security-backend:review
trivy image --scanners vuln weather-security-frontend:review
```

No security scanner was added to CI, per scope. No deployed image, database, volume, or credential was changed.
