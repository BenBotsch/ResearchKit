# Roadmap across all six repositories

The order follows dependencies and not calendar dates.

```mermaid
flowchart TD
    K1["RK-01 Contracts"] --> K2["RK-02 Runner"]
    K2 --> L["LX-01 Applicable version"]
    K2 --> S["SY-01 Tables"]
    K2 --> D["DT-01 Simulator"]
    K2 --> M["MF-01 Media"]
    K1 --> CF["CL-01-01 Clinical fixtures"]
    L --> I["RK-04 Interview"]
    CF --> I
    I --> C["CL-01 Patient model"]
    S --> T["RK-03 Consumer tests"]
    L --> T
    T --> U["RK-06 Comparison view"]
```

RK-04 needs clinical fixtures and CL-01 needs RK-04. The guide leaves this loop open. It is resolved by CL-01-01, which depends on the contracts only and is finished before RK-04 starts.

| Order | Repository | First publishable question | New competence |
|---|---|---|---|
| 1 | LexReason | When does the historical state of the law decide the case? | Knowledge modelling |
| 2 | SyntheticDataLab | Does additional synthesis pay off when real training data is scarce? | Generative models, data quality |
| 3 | DigitalTwinRL | When does a learned strategy save cost compared with MPC? | Dynamic systems and reinforcement learning |
| 4 | ClinicalReasoningLab | Which follow-up question avoids the most omissions? | Clinical data, active information gathering |
| 5 | MediaForensicsLab | Does a detector remain reliable with unknown generators? | Audio, video and domain shift |

The order starts with two very different users of the shared code. The preparation of clinical reference cases can begin early. If the focus is on industry, DigitalTwinRL moves forward.

## Presentation on GitHub

Pins change only after validated releases. A possible selection is LexReason, ClinicalReasoningLab, DigitalTwinRL, SurfaceDefectInspection, PredictiveMaintenanceMLOps and MathLab. MediaForensicsLab suits a focus on media AI and SyntheticDataLab a focus on data engineering. Books and all other projects stay visible in the overview.

The guide proposes the following profile text once the projects exist. Its publication needs the approval of the maintainer.

> I build and evaluate AI systems for real-world engineering problems. My projects compare classical methods with modern models under reproducible conditions, with a focus on evidence, uncertainty and deployment costs.
