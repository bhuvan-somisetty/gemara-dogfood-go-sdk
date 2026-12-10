# Friction log

Everything that slowed me down while writing these artifacts as a Gemara newcomer, ranked by how
much it would cost the next person. Only things I actually hit are listed.

| # | Severity | What happened | Where | Status |
|---|---|---|---|---|
| 1 | High | The first tutorial needs Go only to install CUE, though CUE has prebuilt downloads and Homebrew. | website tutorial | Reported in [website#85](https://github.com/gemaraproj/website/issues/85); being addressed in [website#87](https://github.com/gemaraproj/website/pull/87) |
| 2 | High | The docs don't say what `mapping-references` URL to use while artifacts are unpublished. I only learned in Slack that published artifacts should be linked and local paths are fine while drafting. | website docs | Reported in [website#85](https://github.com/gemaraproj/website/issues/85) (item 2) |
| 3 | Medium | In a `#MultiEntryMapping` the entry ID goes in `entries[].reference-id`, while `#EntryMapping` calls the same thing `entry-id`. I hit this again when mapping controls to guidelines and to OSPS Baseline. | gemara schema | Asked in [website#85](https://github.com/gemaraproj/website/issues/85) (item 3) |
| 4 | Medium | A Policy assessment plan can't point at an evaluation method by ID, so the full method is repeated in every plan (I used a YAML anchor to keep eleven plans in sync). | gemara `policy.cue` | Not reported yet |
| 5 | Medium | GuidanceCatalog, Policy and AuditLog are marked experimental, while ControlCatalog and EvaluationLog are stable. As a newcomer I couldn't tell whether experimental artifacts are fine to publish. | gemara schema | Not reported yet |
| 6 | Low | OSPS Baseline is published as a Gemara 1.2.0 catalog, so a 1.6.0 catalog that maps to it crosses schema versions. It worked, but nothing says whether that is expected. | ossf/security-baseline | Not reported yet |
| 7 | Low | The tutorial looks for `cue` in `~/go/bin`, which is wrong when GOPATH or GOBIN is set. | website tutorial | Fix reviewed in [website#75](https://github.com/gemaraproj/website/pull/75) |

## What went smoothly

- `cue vet` against `github.com/gemaraproj/gemara@v1.6.0` caught every broken link inside a catalog
  (a missing group or applicability ID) with a clear message.
- OSPS Baseline being a Gemara catalog itself meant the CI controls could reuse its requirement IDs
  instead of restating them.
