## 2. ResearchKit und Repo-Grenzen

### Architekturentscheidung

Ein eigenes öffentliches Repository **ResearchKit** enthält unabhängig installierbare Pakete, versionierte Schemas, Konformitätstests und wiederverwendbare Workflows. Jedes Fachprojekt ist ein eigenständig startbarer modularer Monolith. Die Bibliotheken werden beim Build installiert. Kein zentraler laufender Dienst und kein Klonen aller Geschwister-Repos sind erforderlich. Ein Ausfall der zentralen Registry soll reproduzierbare Builds mit lokal archivierten, geprüften Wheels weiterhin zulassen.

```mermaid
flowchart TD
    RK["ResearchKit · veröffentlichte Pakete"] --> A["Verträge und Benchmarks"]
    RK --> B["Optionale Adapter"]
    A --> L["LexReason"]
    A --> C["ClinicalReasoningLab"]
    A --> D["DigitalTwinRL"]
    A --> M["MediaForensicsLab"]
    A --> S["SyntheticDataLab"]
    B --> L
    B --> C
    B --> M
    S -->|"freigegebene Datensatzversion"| D
```

Pfeile zeigen hier die Lieferung von Paketen oder Artefakten. Im Quellcode importiert das Fachprojekt die öffentlichen Schnittstellen des Pakets. ResearchKit importiert keine Fachanwendung. Zwischen den Labs fließen versionierte Datenprodukte, keine internen Python-Klassen.

### Pakete und Verantwortungen

| Vorgeschlagene Distribution | Enthält | Explizit außerhalb |
|---|---|---|
| `bb-research-contracts` | IDs, Zeitangaben, Datenmanifest, RunSpec, MetricSpec, Ergebnisstatus, JSON Schema | Torch, Netzwerk, Datenbanken |
| `bb-research-bench` | deterministische Runner, Splitprüfung, gepaarte Statistik, Ressourcenprotokoll | fachliche Goldlabels, Schwellenwerte |
| `bb-research-artifacts` | lokaler Store, Prüfsummen, atomische Publikation, optional S3 | externe Zugangsfreigabe |
| `bb-research-evidence` | Passagen, Quellen, Aussagen, Widersprüche, Gültigkeitsintervalle | juristische Auslegungsregeln, medizinische Prioritäten |
| `bb-research-interview` | Fragen, Antwortzustände, Kostenbudget, Auswahlstrategien | Pflichtfragen, klinische Eskalation |
| `bb-research-retrieval` | BM25-, Embedding-, Reranking-Ports, RRF, Recall und nDCG | Normgraph, Patientenkohorte |
| `bb-research-uncertainty` | Kalibrierung, Abstention, Brier Score, Risk-Coverage | domänenspezifische Risikogrenzen |
| `bb-research-integrations` | getrennte Extras für MLflow, OpenTelemetry, Inferenz und Storage | verpflichtende Cloud-Konten |
| `bb-research-testkit` | Fake Clock, Mini-Datensätze, Fault Injection, Consumer-Vertragstests | geschützte Testfälle |
| `@benbotsch/research-ui` | optional generierte TS-Typen, Run-Vergleich, Quellenkarte | komplette Oberflächen der fünf Labs |

Namensverfügbarkeit vor Veröffentlichung prüfen. Im ersten Release genügen contracts, bench und testkit. Die anderen Einträge sind Zielgrenzen. Ein Feature wird zentral, wenn zwei reale Nutzer dieselbe Semantik und dieselben Fehlerfälle haben. Unveränderliche Formate früh vereinbaren. Eine einmalig verwendete Fachklasse bleibt lokal.

**Beispiel für saubere Wiederverwendung.** Beide Interviewprojekte kennen `unknown`, `denied`, `reported` und `verified`. Die Entscheidung, ob eine Auskunft für eine rechtliche Prüfung genügt oder eine klinische Rückfrage zwingend ist, liegt in der jeweiligen Policy. Eine gemeinsame Methode `decide_case(domain, ...)` mit vielen Fallunterscheidungen würde diese Grenze verletzen.

### Verzeichnisstruktur

```text
ResearchKit/
  pyproject.toml
  uv.lock
  packages/
    contracts/{pyproject.toml,src/bb_contracts/,tests/}
    bench/{pyproject.toml,src/bb_bench/,tests/}
    testkit/{pyproject.toml,src/bb_testkit/,tests/}
  schemas/{v1/,examples/,invalid/}
  compatibility/{consumers.toml,fixtures/}
  docs/{adr/,migration/,api/}
  .github/workflows/{ci.yml,consumer.yml,release.yml}
```

```text
<Fachprojekt>/
  apps/{api/,web/,cli/}
  src/<name>/{domain/,application/,ports/,adapters/,bootstrap/}
  protocols/<task>/v1/{protocol.yaml,metrics.yaml,splits.json}
  plugins/{baseline/,candidate/}
  data/{manifests/,synthetic_examples/}
  research/{hypotheses/,papers/,ablations/,findings/}
  tests/{unit/,contracts/,integration/,regression/,e2e/}
  reports/{figures/,tables/,limitations.md}
  docs/{architecture/,adr/,examples/,backlog/}
  deploy/
  AGENTS.md · CITATION.cff · MODEL_CARD.md · DATA_CARD.md
  README.md · LICENSE · SECURITY.md · CONTRIBUTING.md
  pyproject.toml · uv.lock
```

### Design Patterns als konkrete Entscheidungen

| Problem | Muster | Umsetzung und Abnahmetest |
|---|---|---|
| Modell oder Datenbank wechseln | Ports & Adapters, Dependency Inversion | Domäne importiert keine Anbieter-SDKs. Derselbe Test läuft mit Fake und echtem Adapter |
| Algorithmen vergleichen | Strategy | Konfiguration wählt registrierte Strategie, gleiche Eingaben für alle |
| Objekte zusammensetzen | Composition Root und Factory | Nur `bootstrap/` erzeugt konkrete Clients. Keine global editierbare Registry |
| Teure Schritte wiederholen | Pipeline mit unveränderlichen Zwischenprodukten | Nach Parserwechsel werden nur abhängige Indizes und Ausgaben neu berechnet |
| Fachliche Fallzustände | State Machine | Ungültiger Übergang von Entwurf zu Veröffentlichung schlägt fehl |
| Lange Jobs | Command und idempotente Verarbeitung | Doppelte Jobzustellung erzeugt genau eine gültige Publikation |
| Seiteneffekte bei DB-Schreibvorgängen | Transactional Outbox bei asynchronem Betrieb | Status und Ereignis in gleicher Transaktion, Consumer dedupliziert |
| Externe Formate ändern sich | Anti-Corruption Layer | FHIR, DICOM, Gesetzes-XML und Simulatorformate an der Grenze übersetzen |
| Metriken und Limits | Decorator | Zeit und Speicher messen, ohne Modellcode zu ändern |
| Neue Algorithmen erproben | Shadow Mode und Feature Flag | Kandidat schreibt eigenen Ergebnissatz, keine Auswirkung auf Referenzentscheidungen |

Für lokale Experimente reicht ein Prozess mit CLI. Erst GPU-Auslastung, fehleranfällige Decoder oder besondere Datenrechte rechtfertigen getrennte Worker. Bei nicht vertrauenswürdigen Medien ist Prozessisolation von Beginn an einzuplanen.

### Paketverwaltung und Release

[uv Workspaces](https://docs.astral.sh/uv/concepts/workspaces/) erlauben mehrere Pakete mit gemeinsamem Lockfile. Das Lockfile des Workspaces gilt innerhalb von ResearchKit. Jedes Fachrepo löst sein eigenes Lockfile mit veröffentlichten Wheels auf. Inkompatible GPU-Stacks gehören in getrennte Umgebungen. Beispiel für das Root-Projekt und danach ein Consumer-Ausschnitt, jeweils eigene Datei.

```toml
[tool.uv.workspace]
members = ["packages/*"]
```

```toml
[project]
name = "lexreason"
version = "0.1.0"
requires-python = ">=3.12,<3.14"
dependencies = ["bb-research-contracts>=1.0,<2", "bb-research-bench>=1.0,<2"]

[project.entry-points."bb_research.strategies.v1"]
lex_temporal = "lexreason.adapters.temporal:TemporalRetriever"
```

Der Consumer-Ausschnitt setzt ein künftiges stabiles 1.x-Release voraus. Vor 1.0 nur explizit kompatible Minor-Linien zulassen. Das Paket wird mit Build-Backend und Paketmetadaten installiert. [PyPA Entry Points](https://packaging.python.org/en/latest/specifications/entry-points/) stellen nur den Entdeckungsmechanismus bereit. Vor dem Import Distribution, Version, Namen und erwartetes Ziel gegen einen freigegebenen Katalog prüfen. Keine dynamischen Imports aus Nutzertexten. Unbekannte oder doppelte Einträge stoppen den Lauf.

| Änderung | Paketversion | Benchmark-Folge |
|---|---|---|
| Korrekte zusätzliche optionale Ausgabe | Minor | Alte Reader über Versionsadapter weiter testen |
| Inkompatible Pflichtfelder | Major | Migration mit Originalkopie und Rücklesetest |
| Fehler im Metriknenner | Patch möglich | Neue MetricSpec-Version, alte Werte als überholt markieren, beide Modelle neu auswerten |
| Umbenannter Prompt oder anderes Modellgewicht | Paket eventuell gleich | Neue Komponentenrevision mit Digest |
| Anderer Datensplit oder Fallbestand | Keine Codeänderung nötig | Neue Benchmark-Kohorte, Brückenlauf mit alter Baseline |

Veröffentlichung über einen Pull Request je Consumer. Zuerst Vorab-Wheels gegen alle fünf Mini-Suiten testen. Dann freigeben, Lockfiles einzeln aktualisieren und bei Regression das vorherige Lockfile samt Artefakt-Manifest wiederherstellen. Keine automatische Aktualisierung auf `main`.

