# ADR-022 Local artifact store

Status: proposed

Date: 2026-12-31

## Context

A cancelled run must not leave a half-published artifact, and a repeated delivery must leave exactly one final result. The guide names the parts of a cache key, but neither the layout of the store nor the behaviour for different content under the same name.

## Decision

- The store is the package `bb-research-artifacts`. It depends on `bb-research-contracts` only and writes to a local folder.
- All files of a run or of a cached result are prepared in `_staging` and become visible by renaming their folder. A publication is complete and cannot be extended later.
- The name of a publication is the ID of a run or a cache key. The same content under the same name changes nothing. Another content is an error, and the first publication stays.
- `_artifacts.json` contains the `Artifact` records and a digest over them. `find` checks every file before it returns anything.
- An artifact inherits the strictest data class of its inputs. A stricter class can be set, a weaker one is refused. At least one input has to be named.
- A cache key is the digest of schema, data, access scope, model, code and parameters. Every part has to be given. Only the digest is stored, because parameters may contain confidential text.
- The retention is the name of a rule. The store does not interpret it and deletes nothing that was published.

## Alternatives

Files that are stored under their digest would save space for equal content. Several access classes and retention rules could then share one file, and a deletion would have to count its uses. A database could store the files in a transaction, but large models would make it unwieldy. A marker file that is written last would need no renaming, but every reader would have to look for it.

## Consequences

The runner still writes to its own folder and does not use the store. The lab decides which files of a run it publishes. The files then exist twice until the folder of the run is deleted.

`find` reads all files, so its duration grows with their size. A method that does not calculate deterministically leads to an error when two processes fill the same cache entry with different results.

The store checks no permissions. The access scope only separates cache entries, and the rights of the file system decide who can read them. Whoever can write to the folder can replace the files together with their manifest. The digest of an artifact that another record names, such as a review, reveals this.

The renaming is atomic within one local file system. Network drives are not covered. On Windows, a program that has a file of the unfinished folder open, for example a virus scanner, can make the renaming fail. Nothing is published then, and the call can be repeated. Windows also offers no call that writes the names in a folder to the disk, so a power failure right after a publication can undo it.

A killed process leaves its files in `_staging`. They are never visible and have to be deleted by hand.

## Origin

The choices were made during RK-05-01. They need the confirmation of the maintainer.
