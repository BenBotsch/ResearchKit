# Packaging and release

[uv workspaces](https://docs.astral.sh/uv/concepts/workspaces/) allow several packages with one lockfile. The lockfile of the workspace applies inside ResearchKit. Each lab resolves its own lockfile with published wheels. Incompatible GPU stacks belong in separate environments.

The root project contains the workspace.

```toml
[tool.uv.workspace]
members = ["packages/*"]
```

A consumer declares its dependencies and registers its strategies.

```toml
[project]
name = "lexreason"
version = "0.1.0"
requires-python = ">=3.12,<3.14"
dependencies = ["bb-research-contracts>=1.0,<2", "bb-research-bench>=1.0,<2"]

[project.entry-points."bb_research.strategies.v1"]
lex_temporal = "lexreason.adapters.temporal:TemporalRetriever"
```

The consumer example assumes a future stable 1.x release. Before 1.0, only minor lines that are explicitly compatible are allowed. [Entry points](https://packaging.python.org/en/latest/specifications/entry-points/) provide discovery only. Before the import, distribution, version, name and expected target are checked against an approved catalogue. Nothing is imported from user text, and unknown or duplicate entries stop the run. The availability of the package names must be checked before the first publication.

On 2026-12-31 the PyPI JSON interface returned 404 for `bb-research-contracts`, `bb-research-bench`, `bb-research-testkit`, `bb-research-artifacts`, `bb-research-evidence`, `bb-research-interview`, `bb-research-retrieval`, `bb-research-uncertainty` and `bb-research-integrations`. The npm registry returned 404 for `@benbotsch/research-ui`. No project was visible under these names on that day. The result reserves nothing and does not prove that a registration would be accepted, so the check is repeated directly before the first publication.

## Versioning

| Change | Package version | Consequence for benchmarks |
|---|---|---|
| Correct additional optional output | Minor | Keep testing older readers through version adapters |
| Incompatible required fields | Major | Migration with a copy of the original and a read-back test |
| Error in a metric denominator | Patch possible | New MetricSpec version, old values marked as superseded, both models evaluated again |
| Renamed prompt or different model weights | Possibly unchanged | New component revision with digest |
| Different data split or case set | No code change needed | New benchmark cohort and a bridging run with the old baseline |

## Publishing to PyPI

`bb-research-contracts` and `bb-research-bench` are published together by `.github/workflows/release.yml`. The workflow uses [trusted publishing](https://docs.pypi.org/trusted-publishers/), so no token is stored. A manual run on a branch builds and tests both packages without publishing them.

The maintainer prepares the first release once.

1. Create the GitHub environments `pypi-contracts` and `pypi-bench` with a required reviewer.
2. Repeat the check of both names on PyPI.
3. Add a pending publisher on PyPI for each project, with the owner `BenBotsch`, the repository `ResearchKit`, the workflow `release.yml` and the environment of the package. A pending publisher does not reserve the name.

Each package has its own environment, because PyPI does not state whether two pending publishers may share one configuration.

Every release then follows the same steps.

1. Set the version of both packages, date the section in `CHANGELOG.md` and update the lockfile.
2. Run `python scripts/check_release.py v0.1.0` with the new version.
3. Bring the commit to `main` with a pull request and create the tag there.
4. Approve the two environments in the workflow run.
5. Install both packages from PyPI in a fresh environment.

A published version cannot be replaced. A faulty version is yanked on PyPI, which keeps it available for lockfiles that already name it. The correction gets a new version, and consumers return to their previous lockfile until then.

## Archive for an installation without PyPI

The script builds a folder with all wheels, their hashes and an SBOM. It needs the registry once and refuses a file whose hash differs from `uv.lock`.

```sh
uv run python scripts/wheel_archive.py build dist/archive
uv run python scripts/wheel_archive.py verify dist/archive
```

A lab installs and builds from this folder without a registry. The hashes in `requirements.txt` reject a package with the same name from another supplier.

```sh
uv pip install --offline --no-index --find-links archive -c archive/requirements.txt bb-research-bench
uv build --offline --no-index --find-links archive --build-constraints archive/requirements.txt --require-hashes
```

The folder is not committed and not uploaded by CI, because it can be built again from the commit. [ADR-021](../adr/ADR-021-wheel-archive.md) explains the choices and limits.

## Files that are copied and not packaged

Some files are copied from a template, because a package would not fit them. `scripts/template_drift.toml` lists them with their template and their consumers. The report shows which copies differ.

```sh
uv run python scripts/template_drift.py
```

The report reads the commit `origin/develop` of the clones that lie next to this repository. It does not fetch and it ignores uncommitted changes, so `git fetch` in each clone comes first. `--root` and `--ref` select another folder or commit. The report writes no file, and it does not run in CI, because the clones are missing there.

| Status | Meaning |
|---|---|
| `identical` | The shared part equals the template |
| `changed` | The shared part differs, and the report names the parts and a fingerprint |
| `missing` | The consumer has no such file |
| `recorded` | The difference is intended, and the report shows its reason |
| `unavailable` | There is no local clone with this commit |

An intended deviation is recorded in the list with its fingerprint and its reason. When the template or the copy changes later, the fingerprint no longer fits and the report shows the difference again. A repository takes over a change through a pull request.

## Release sequence

1. Test pre-release wheels against the mini suites of all consumers.
2. Approve the release.
3. Update the lockfile of each consumer in its own pull request.
4. After a regression, restore the previous lockfile together with its artifact manifest.

Nothing updates `main` automatically.
