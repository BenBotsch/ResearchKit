# Starting point in the existing portfolio

The table lists what the new projects can reuse. The results are statements from the respective repositories, taken from samples of their descriptions on 31 December 2026. There was no full code audit and no new replication.

| Existing repository | Visible evidence | Use in the new projects |
|---|---|---|
| [GraphRAGLab](https://github.com/BenBotsch/GraphRAGLab) | SciFact nDCG@10 from 0.668 to 0.698 with hybrid search, no reported additional benefit of the keyword graph | Retriever port, paired comparisons, citation check. Test the domain graph separately. |
| [ReviewGate](https://github.com/BenBotsch/ReviewGate) | LangGraph, explicit approval before changes | Bind review status, diff and approval to an artifact version |
| [VoiceDesk](https://github.com/BenBotsch/VoiceDesk) | 44 of 49 text inputs, compared with 26 when the model decides alone, 25 under strong noise | Structured extraction, binding rules, tests under disturbance |
| [MathLab](https://github.com/BenBotsch/MathLab) | Lean 4, MCP, React, pgvector, tracing. 24 of 24 compared with 4 of 24 attempts on 12 elementary tasks | Separate proposal and independent check. Formal proof is not the same as domain plausibility. |
| [SurfaceDefectInspection](https://github.com/BenBotsch/SurfaceDefectInspection) | NEU-DET, HOG with SVM slightly above 60 percent, ResNet18 above 99 percent on 180 test images, ONNX and C++ | Downstream test for synthetic images, new difficult test groups because of the ceiling effect |
| [PredictiveMaintenanceMLOps](https://github.com/BenBotsch/PredictiveMaintenanceMLOps) | PR-AUC 0.882, 37 of 51 failures with two false alarms | MLflow, promotion, drift, reference model |
| [RemoteSensingVQA](https://github.com/BenBotsch/RemoteSensingVQA) | Qwen2-VL with LoRA from 49.4 to 82.2 percent, majority class 57.5 percent | Small models, control group without images, resource protocol |
| [FigureKit](https://github.com/BenBotsch/FigureKit) | Uniform scientific figures | Remains its own package, optional in reports |
| [MLOpsTemplate](https://github.com/BenBotsch/MLOpsTemplate) | Training, registry, API | Initial project scaffold |
| [AgenticEngineeringTemplate](https://github.com/BenBotsch/AgenticEngineeringTemplate) | Agent rules and reviews | Common working rules, project-specific prohibitions |
| [UniversalProjectTemplate](https://github.com/BenBotsch/UniversalProjectTemplate) | Governance and CI | Start files, issue templates |
| [DockerPlayground](https://github.com/BenBotsch/DockerPlayground) | Reproducible C++ builds | Optional native inference |
| [ConanPlayground](https://github.com/BenBotsch/ConanPlayground) | Conan 2, lockfiles | Native dependencies |
| [Maschinelles-Lernen](https://github.com/BenBotsch/Maschinelles-Lernen) | Textbook examples | Understandable baselines and teaching |
| [BenBotsch](https://github.com/BenBotsch/BenBotsch) | Profile, books and portfolio | Curated results and entry points to demos |

The common theme is verifiable decisions under uncertainty. A wrong version of a law, an invented clinical finding, an impossible battery state, a false manipulation warning and a synthetic duplicate each need their own check.
