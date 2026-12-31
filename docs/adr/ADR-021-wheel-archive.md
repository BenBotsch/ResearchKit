# ADR-021 Wheel archive

Status: proposed

Date: 2026-12-31

## Context

ADR-001 plans that released wheels are archived locally and verified by checksum. A lab has to be built and installed while the registry is unavailable, and a package from an unknown supplier has to be rejected. The archive should not make the repository or its storage on GitHub grow.

## Decision

- `scripts/wheel_archive.py` writes a folder with the wheels of this repository, all wheels that are needed to build and run them, `requirements.txt` with hashes, `sbom.json` and `SHA256SUMS`.
- The build backend is locked in the dependency group `build`. The wheels of this repository are built offline with the archived tools.
- PyPI is the only approved supplier. The names of this repository may only come from the repository itself. Another source in `uv.lock` stops the build, and so does a download with another hash.
- A consumer installs with `requirements.txt`, so uv compares every wheel with its hash.
- `sbom.json` is the CycloneDX export of uv with the hash of every wheel. It has no time and no serial number, so the same commit leads to the same archive on the same operating system with the same version of uv.
- The archive is never committed. CI builds, verifies and discards it. It is stored permanently only as an attachment of a GitHub release, which RK-03-04 introduces.

## Alternatives

Wheels in Git would stay in every clone forever, even after they are deleted. Git LFS has a limited quota. An upload as a CI artifact for every commit would store files that nobody needs, because the archive can be built again from the commit. An own package index would be a central service, which ADR-001 excludes.

## Consequences

The archive had a size of 482 KB on 2026-12-31. This includes the build backend but neither the development tools nor the dependencies of a lab. A lab that needs further packages archives them itself.

Whoever can replace all files of an archive can also replace its checksums. `build` and `verify` therefore print the digest of `SHA256SUMS`, which has to be stored in another place, for example in the notes of a release.

A wheel records the operating system and the file permissions of its build. An archive from Windows therefore has other digests than one from Linux, although the files in the wheels are the same. The archive of a release has to be built on Linux together with the published wheels.

A dependency without a wheel for all platforms stops the build. The archive then has to be extended by wheels per platform.

The CycloneDX export of uv is experimental, so a new version of uv may change `sbom.json`.

## Origin

The choices were made during RK-03-02. They need the confirmation of the maintainer.
