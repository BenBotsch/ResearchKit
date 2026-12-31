# ADR-011 Protocols, components and runs

Status: proposed

Date: 2026-12-31

## Context

The [data contracts](../architecture/data-contracts.md) name the required fields of ComponentSpec, Protocol, MetricSpec and RunSpec, but they leave several forms open. They do not say what a component digest covers, how a study plan separates components from settings, or which fields belong to the fingerprint of a run.

## Decision

- The `digest` of a ComponentSpec covers its files and is supplied by the caller. The `fingerprint` covers the whole specification with its settings. A run stores the fingerprint, so a changed setting is visible in every run.
- Settings are flat numbers, texts and truth values. Nested values are written with dots in the name.
- A metric keeps missing cases in the denominator or becomes `undefined`. There is no policy that drops cases.
- A protocol cannot be changed. `revise` returns a copy with the next version, and a catalogue rejects one reference with two contents. The same rule applies to components and metrics.
- A RunSpec stores the protocol, the split and the environment as a reference together with its digest. Its fingerprint covers every field except `id` and `study_id`.
- In a variant of a study plan a text is always a reference to a component, and its key is the role. Other texts belong in `fixed`. A variant cannot override a fixed setting.
- `resolve` reports all open references at once. It also stops when the intended use is not permitted, when the split belongs to other data, when the resampling unit or the failure policy contradicts the dataset or the protocol, and when two variants have the same content.
- The resolver returns the runs and the canonical JSON behind each `config_digest`. It contains the software versions and the dataset manifest with its rights.
- A run ID has the form `study.variant.s17.a1` with the seed and the attempt. A retry has another ID and the same fingerprint.

## Alternatives

A separate mapping of roles in every variant would be more explicit, but the study plan from the guide would need a new form. A single digest for files and settings would hide which of the two has changed.

## Consequences

The caller computes the digest of the files and lists the software versions, because the contracts neither read files nor inspect the installation. The runner in RK-02-02 will do both. Whether the schema of a dataset fits the input schema of the protocol is not checked, because no rule for this exists yet. The values `disabled` and `enabled` for the network are only stored here, and the runner has to enforce them.

## Origin

The choices were made during RK-01-04 and need the confirmation of the maintainer.
