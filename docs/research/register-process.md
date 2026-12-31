# Research register

New papers from arXiv, ACL Anthology, OpenReview, journals, model cards and official releases are reviewed monthly. Legal sources are checked more often through a permitted channel if a lab promises to be current. Each report names the last verified state of its sources. A failed synchronisation is marked visibly, and nothing switches to a new state automatically.

| Field | Rule |
|---|---|
| paper_id, revision, URL | Stable DOI or arXiv ID with the version that was actually checked |
| status | Preprint, peer-reviewed publication, official documentation or own experiment |
| claim and task | One concrete, refutable statement for exactly one task |
| code, weights, data | Availability, origin, licence, access and hash, each recorded separately |
| protocol_match | Same population, splits, information, metric and budget? |
| reproduction | Pending, partial, reproduced, contradictory or blocked |
| decision | Adopt, keep as alternative, check again or reject |
| revisit | Trigger such as new weights, new dataset, correction or change of licence |

A publication guarantees neither open weights nor data that may be redistributed. All links are starting points. Access, current terms and the concrete revision are fixed per source before a pipeline uses it.

Each repository keeps its own entries in `docs/research/register.md`.
