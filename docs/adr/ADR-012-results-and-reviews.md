# ADR-012 Results and reviews

Status: accepted

Date: 2026-12-31

## Context

The [data contracts](../architecture/data-contracts.md) name the required fields of Prediction, Evidence, Score, Artifact and Review. They do not define the values of `relation`, the form of a locator, the order of the data classes or the way in which a missing score states its reason.

## Decision

- A prediction with the status `abstain` or `failed` has neither a value nor a confidence and always a reason code. With the status `ok` it has a value, which may also be `false`, `0` or an empty text. A wrong answer keeps the status `ok`, because only a metric decides whether an answer is correct.
- The answer is stored as canonical JSON text, so a prediction cannot be changed afterwards.
- A score gets the additional fields `status` and `reason_code`. `undefined` and `failed` permit neither an estimate nor bounds. The lower bound, the upper bound and the versioned method appear together or not at all.
- A stratum of `null` means all cases.
- The relation of evidence is `supports`, `contradicts` or `context`. The validity is half-open, so `valid_to` is the first day after it. The reference experiment uses the same rule.
- The data classes are ordered from `public` through `synthetic-reviewed` and `restricted` to `sensitive`. An artifact is at least as strict as its strictest input, and a missing input is an error.
- An artifact is stored under a relative path without `..` or under a source as in the dataset manifest. Absolute paths and `file` addresses are rejected.
- A review stores a role and never a name. It approves an artifact only while the digest is the same.
- `metric_result.schema.json` stays unchanged as the minimal format. `score.schema.json` is the full format and uses the general pattern for references, which permits digits. RK-01-06 decides about the pattern of the minimal format.

## Alternatives

A structured locator per medium would allow more checks, but no lab has defined its needs yet. Extending the minimal format would have decided the open question of RK-01-06 in passing.

## Consequences

The locator is a line of text, so the contract cannot check whether the place exists. Reason codes are free names, and RK-02-06 defines the first list. `check_inputs` has to be called by the runner, because an artifact does not list its inputs. The bounds of a score need not enclose the estimate, because some bootstrap methods do not guarantee this.

## Origin

The choices were made during RK-01-05. The maintainer accepted them on 2026-12-31.
