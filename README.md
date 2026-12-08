# Gemara dogfood draft: go-gemara SDK

A small try at describing the [go-gemara](https://github.com/gemaraproj/go-gemara) SDK
with Gemara itself, in the spirit of the "Dogfooding Gemara's Onboarding" idea: capture the
project's own capabilities, failure modes and controls as Gemara artifacts.

| File | Gemara type | What it holds |
|---|---|---|
| `go-gemara-capabilities.yaml` | CapabilityCatalog | 4 things the SDK does: typed document loading, Go types generated from the CUE schemas, OSCAL export, bundle and artifact resolution |
| `go-gemara-failure-modes.yaml` | ThreatCatalog | 4 ways it could fail its users, each linked to the capabilities above |
| `go-gemara-controls.yaml` | ControlCatalog | 4 controls, one per failure mode, each with 2 assessment requirements scoped to "every change" or "every release" |

Together they form one chain: **capability → threat → control**.

| Capability | Threat | Control |
|---|---|---|
| CAP01, CAP02: typed loading, generated Go types | THR01: Go types fall behind the schema | CTL01: regenerate and check Go types against the schema |
| CAP01: typed loading | THR02: loading accepts a document the schema rejects | CTL02: validate documents when loading them |
| CAP03: OSCAL export | THR03: OSCAL export loses or changes content | CTL03: test OSCAL export against reviewed output |
| CAP04: bundle resolution | THR04: resolution picks the wrong import | CTL04: make bundle resolution explicit |

The failure modes describe what could go wrong, and the controls are proposals that would
address them. Neither is a claim about what the SDK does today. Capabilities come from the
go-gemara README and package layout.

## Validate

Needs the CUE tool (`go install cuelang.org/go/cmd/cue@latest`).

```
cue vet -c -d '#CapabilityCatalog' github.com/gemaraproj/gemara@v1.6.0 go-gemara-capabilities.yaml
cue vet -c -d '#ThreatCatalog' github.com/gemaraproj/gemara@v1.6.0 go-gemara-failure-modes.yaml
cue vet -c -d '#ControlCatalog' github.com/gemaraproj/gemara@v1.6.0 go-gemara-controls.yaml
```

All three print nothing, which means they are valid against Gemara v1.6.0. The schema checks
the links inside a catalog too: a control whose applicability or group ID doesn't exist is rejected.

## Linking the catalogs

A catalog points at another one through a URL in `metadata.mapping-references`.
The Gemara spec expects that URL to be a published artifact, not a local path (local paths are fine
while drafting). Until anyone can publish to [grc.store](https://grc.store), a file on a tagged GitHub
release is fine for now:

- the threat catalog links to the capability catalog on the
  [v0.1.0 release](https://github.com/bhuvan-somisetty/gemara-dogfood-go-sdk/releases/tag/v0.1.0);
- the control catalog links to the threat catalog on the same release.
