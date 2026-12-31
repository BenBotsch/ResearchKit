# ADR-007 Canonical JSON, identifiers and values

Status: accepted

Date: 2026-12-31

## Context

The guide asks for typed identifiers, reproducible digests, UTC timestamps, calendar days with a jurisdiction, values with a unit and money in minor units or as decimal. It leaves several details open that change every digest, so they have to be fixed before the first record is stored.

## Decision

- The canonical form is JSON in UTF-8 with keys sorted by code point, without whitespace and without NaN or infinity. The digest is the SHA-256 of these bytes in lowercase hexadecimal digits.
- Numbers use the shortest text that Python reads back unchanged. The integer `1` and the float `1.0` have different digests. Negative zero is written as `0.0`.
- Strings are not normalised. Two Unicode spellings of the same letter therefore have different digests.
- Identifiers and reference names consist of lowercase ASCII letters and digits, separated by single dots, underscores or hyphens, with at most 128 characters. Each kind of identifier is a separate type.
- Timestamps are stored in UTC with microseconds. Leap seconds and finer fractions are rejected.
- Quantities store a float and a unit in printable ASCII. UCUM codes are recommended, and only the form is checked.
- Money is an exact decimal amount in the main unit of the currency. It is written as text without trailing zeros.

## Alternatives

[RFC 8785](https://www.rfc-editor.org/rfc/rfc8785) defines a canonical JSON that does not depend on a programming language. It writes numbers like JavaScript, so `1` and `1.0` become equal and large integers lose precision. It is the better choice as soon as a program in another language has to compute digests. The present form matches the reference experiment for ASCII text and needs no further package.

Money in minor units needs the number of decimal places of each currency and cannot express prices below one cent. Decimal amounts avoid both limits.

## Consequences

A change to one of these rules changes digests and needs a new major version with a migration. External case names with capital letters or spaces have to be mapped to identifiers by the importer. The pattern for metrics in `metric_result.schema.json` is stricter than the pattern for references, and RK-01-06 decides how both fit together.

## Origin

The requirements come from chapter 3 of the guide. The details were chosen during RK-01-02. The maintainer accepted them on 2026-12-31.
