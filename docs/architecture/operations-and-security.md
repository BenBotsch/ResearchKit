# Operations and security

## Operating profiles

| Profile | Components | Purpose |
|---|---|---|
| Local CPU | Python 3.12, uv, JSONL or SQLite, small fixtures, pytest | Each demo without external services |
| Single GPU | PyTorch, optionally llama.cpp or Ollama, model cache, local measurement | Research on an 8 GB card |
| Team | FastAPI, PostgreSQL, artifact store, MLflow, OpenTelemetry, React | Parallel studies with roles |
| Scaling when needed | Isolated workers, queue, object storage, Prometheus and Grafana, later Kubernetes | Independent boundaries of compute or trust |

The available Quadro RTX 4000 and RTX 3050 are profiled separately. Their VRAM is not planned as shared memory. Work starts with CPU baselines, small embeddings, 4B quantisation, short context and batch size one. Weights, KV cache, activations and driver share the memory, so no variant is promised to fit into 8 GB. Small 2D datasets, frozen encoders, LoRA or QLoRA and gradient accumulation have priority. Larger diffusion and video runs are optional. An out-of-memory error stays visible in the result as a resource failure.

Paths use pathlib, text is UTF-8, time is UTC and paths are resolved through the configuration. With WSL2, data stays in the Linux file system when many small files are read. CPU contract tests run on Windows and Ubuntu. GPU performance is compared within one machine class only. C++20, CMake, Conan and ONNX need a proven requirement for inference. A native port compares preprocessing, input tensors and output tensors within a documented tolerance.

## Threat model

| Risk | Control | Evidence |
|---|---|---|
| Data leaves through traces | Allowlist of fields, no raw prompts, personal objects or media in telemetry | Artificial markers must not appear in logs and reports |
| Instructions inside sources | Sources are data, system rules are separate, the extractor has no tool rights | A document with a foreign instruction changes no permission |
| Unsafe model artifacts | Permitted versioned sources, hash and origin check, Safetensors preferred, no uncontrolled code execution | A damaged download ends the import before the model starts |
| Package confusion | Unique package source, lockfile, approved wheels, dependency check | An unknown supplier is rejected |
| Foreign media and archives | Isolated decoder without network rights, limits for size, paths, resolution and compute time | A damaged file leads to a controlled error |
| Access to foreign cases | Authorisation per object and request, separate stores, minimal rights | A second test identity cannot read case or artifact |
| Double execution | Unique key, atomic commit, idempotent consumer | Repeated delivery leaves one final result |
| Poisoned cache | Key contains schema, data, access scope, model, code and parameters | A change of role or model forces a separate entry |
| Test data in training | Isolated test volume, hash and group check, access in the scorer only | A deliberately overlapping ID blocks the run |
| Faulty approval | Review with artifact digest, audit event, immutable release | A change requires a new approval |

The data classes `public`, `synthetic-reviewed`, `restricted` and `sensitive` are set explicitly. Data of unknown origin stays blocked, and sensitive processing is disabled by default. Possible real applications have to settle data minimisation, legal basis, deletion, permissions, retention, deletion of backups and, if necessary, a data protection impact assessment beforehand. A pseudonymised dataset can still be personal data. Deletable content is kept apart from immutable technical events, and a permanent audit log contains no identifying values.

## CI/CD with few minutes

1. **Pull request.** Affected packages and their dependent consumer suites are selected. Formatting, lint, types, schema and import boundaries run first, followed by unit and property tests. Shared contracts always run all five mini suites. There is no GPU, no real case and no external model request.
2. **Merge.** Wheels are built and installed in a fresh environment, command line and API are tested, a Docker image is built if relevant, an SBOM is generated and dependencies are checked. A separate job proves that no local workspace import hides a missing wheel.
3. **Scheduled development run.** A controlled runner starts benchmarks with released development data when inputs or components are new. Unchanged expensive features come from validated caches. Unreviewed external pull requests never run on private runners.
4. **Release.** A manual start covers protected holdouts, result review, artifact attestation, changelog and reproducible reports. Confidential files are never pushed automatically, and limits for cost and runtime apply.
5. **After the release.** The rollback to the previous artifact version is tested. Changed sources and software versions count as new candidates. A scheduled update run opens a reviewable proposal when needed.

[GitHub recommends pinning actions to full commit SHAs](https://docs.github.com/en/actions/reference/security/secure-use). The default permission is `contents: read`, and write or OIDC rights exist only in release jobs that need them. Reusable workflows are referenced immutably as well. The repositories contain no long-lived publishing tokens. [MLflow Dataset Tracking](https://mlflow.org/docs/latest/dataset) can reference datasets, while the canonical manifests keep their portable format.

## Observability and recovery

A trace covers `resolve → load → preprocess → infer → score → publish`. Its attributes are run ID, component ID, duration, size class and error code. Span names contain no case text. Prometheus metrics cover queue length, attempts, error rates, resources and latency without case IDs as labels. The interface distinguishes data errors, model errors, policy stops and infrastructure errors.

Only temporary network errors are retried, with limited backoff and jitter. Faulty input and prohibited operations end immediately. A running benchmark never replaces an unavailable model silently, and an explicit fallback is a variant of its own. Recovery is tested monthly with a mini study from data manifest and artifact archive.
