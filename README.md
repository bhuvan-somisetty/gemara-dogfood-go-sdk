# Gemara dogfood: go-gemara from design to audit

The [go-gemara](https://github.com/gemaraproj/go-gemara) SDK described with Gemara itself, end to end:
its objectives, capabilities, failure modes and controls, a policy that adopts the controls, an
evaluation log produced by checking the real repository, and an audit of the result. All eight
artifacts are valid against Gemara v1.6.0, and CI checks that on every push and every day.

This follows the "Dogfooding Gemara's Onboarding" idea: walk a Gemara project through the Gemara
model, keep a log of what trips up a newcomer, and leave a working example of every artifact type.

## The chain

| Step | File | Gemara type | What it holds |
|---|---|---|---|
| Design | `go-gemara-guidance.yaml` | GuidanceCatalog | 7 objectives for the SDK and how it is changed and released |
| Design | `go-gemara-capabilities.yaml` | CapabilityCatalog | 4 things the SDK does |
| Design | `go-gemara-failure-modes.yaml` | ThreatCatalog | 4 ways it could fail its users |
| Controls | `go-gemara-controls.yaml` | ControlCatalog | 4 proposed SDK controls, one per failure mode |
| Controls | `go-gemara-ci-controls.yaml` | ControlCatalog | 6 CI and pre-release controls (11 assessment requirements), each mapped to an objective and to OSPS Baseline |
| Policy | `go-gemara-policy.yaml` | Policy | Adopts the CI controls, sets scope, owners and an assessment plan per requirement |
| Evaluation | `logs/evaluation-log.yaml` | EvaluationLog | Written by `evaluate.py` from the live go-gemara repository, with evidence for each requirement |
| Audit | `go-gemara-audit-log.yaml` | AuditLog | One pre-release audit of v0.13.0: strengths, one gap, one observation |

Plus [`FRICTION-LOG.md`](FRICTION-LOG.md): seven newcomer friction points, ranked by severity.

## What the evaluation found (2026-12-10)

| Control | Result | Evidence |
|---|---|---|
| CI01 Changes reach main only through checked pull requests | Passed | main requires pull requests, blocks force push and deletion, requires the DCO and CI checks |
| CI02 Tests and sign-off on every change | Passed | `ci.yml` runs `go test ./...` on pull requests; DCO is a required check |
| CI03 Workflows declare their permissions | Passed | all 7 workflows set permissions |
| CI04 Releases are identifiable and documented | Passed | v0.13.0 is a semantic version with release notes |
| CI05 Releases can be verified | **Failed** | v0.13.0 is a lightweight tag with no signature or signed manifest (OSPS-BR-06.01) |
| CI06 License, contribution guide, security contacts | Passed | Apache-2.0 LICENSE, CONTRIBUTING.md, organization SECURITY.md |

The audit log records the release-signing gap with a recommendation, and notes that the security
policy only lives at the organization level.

## How the links work

- Every CI control maps to a guideline in the guidance catalog and reuses the matching
  [OSPS Baseline](https://github.com/ossf/security-baseline) requirement IDs (OSPS Baseline is itself
  published as a Gemara ControlCatalog).
- The policy imports the guidance and the CI control catalog; each assessment plan names one requirement.
- Each assessment log in the evaluation log points at its requirement and its assessment plan.
- The audit log's results point back at controls and at entries in the evaluation log.
- Catalogs reference each other through `metadata.mapping-references` URLs on tagged releases of
  this repo, since published artifacts are expected there and local paths are only for drafts.

## Run it

```
pip install -r requirements.txt
python evaluate.py          # set GITHUB_TOKEN for a higher API rate limit
```

Validate everything (needs CUE, `go install cuelang.org/go/cmd/cue@v0.18.0`):

```
M=github.com/gemaraproj/gemara@v1.6.0
cue vet -c -d '#GuidanceCatalog'   $M go-gemara-guidance.yaml
cue vet -c -d '#CapabilityCatalog' $M go-gemara-capabilities.yaml
cue vet -c -d '#ThreatCatalog'     $M go-gemara-failure-modes.yaml
cue vet -c -d '#ControlCatalog'    $M go-gemara-controls.yaml
cue vet -c -d '#ControlCatalog'    $M go-gemara-ci-controls.yaml
cue vet -c -d '#Policy'            $M go-gemara-policy.yaml
cue vet -c -d '#EvaluationLog'     $M logs/evaluation-log.yaml
cue vet -c -d '#AuditLog'          $M go-gemara-audit-log.yaml
```

No output means valid. The [evaluate workflow](.github/workflows/evaluate.yml) runs both steps on every
push and daily, and keeps the fresh evaluation log as a build artifact.

## Limits

- The SDK controls in `go-gemara-controls.yaml` are proposals, not a claim about what the SDK does today.
- The evaluation reads public repository settings through the GitHub API; settings that need admin
  access (for example MFA enforcement) are not checked.
- The audit is one run against v0.13.0, written by a newcomer, not a review by the maintainers.

## License

Apache-2.0, see [LICENSE](LICENSE).
