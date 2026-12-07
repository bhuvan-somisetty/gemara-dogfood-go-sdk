# Gemara dogfood draft: go-gemara SDK

A first, small try at describing the [go-gemara](https://github.com/gemaraproj/go-gemara) SDK
with Gemara itself, in the spirit of the "Dogfooding Gemara's Onboarding" idea: capture the
project's own capabilities and failure modes as Gemara artifacts.

| File | Gemara type | What it holds |
|---|---|---|
| `go-gemara-capabilities.yaml` | CapabilityCatalog | 4 things the SDK does: typed document loading, Go types generated from the CUE schemas, OSCAL export, bundle and artifact resolution |
| `go-gemara-failure-modes.yaml` | ThreatCatalog | 4 ways it could fail its users, each linked to the capabilities above |

The failure modes describe what could go wrong. They are not claims that the SDK does this
today. Capabilities come from the go-gemara README and package layout.

## Validate

Needs the CUE tool (`go install cuelang.org/go/cmd/cue@latest`).

```
cue vet -c -d '#CapabilityCatalog' github.com/gemaraproj/gemara@v1.6.0 go-gemara-capabilities.yaml
cue vet -c -d '#ThreatCatalog' github.com/gemaraproj/gemara@v1.6.0 go-gemara-failure-modes.yaml
```

Both print nothing, which means they are valid against Gemara v1.6.0.

## Linking the two catalogs

A threat catalog points at its capability catalog through a URL in `metadata.mapping-references`.
The Gemara spec expects that URL to be a published artifact, not a local path (local paths are fine
while drafting). Until anyone can publish to [grc.store](https://grc.store), a file on a tagged GitHub
release is fine for now, so the capability catalog is attached to the
[v0.1.0 release](https://github.com/bhuvan-somisetty/gemara-dogfood-go-sdk/releases/tag/v0.1.0) and the
threat catalog links to that file.
