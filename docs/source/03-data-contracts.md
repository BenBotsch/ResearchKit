## 3. Datenverträge und Schnittstellen

### Gemeinsames Datenmodell

```mermaid
erDiagram
    DATASET ||--o{ SPLIT : defines
    SPLIT ||--o{ RUN : supplies
    PROTOCOL ||--o{ RUN : governs
    COMPONENT ||--o{ RUN : implements
    RUN ||--o{ PREDICTION : produces
    RUN ||--o{ ARTIFACT : writes
    PREDICTION ||--o{ EVIDENCE : cites
    RUN ||--o{ SCORE : measures
    SCORE }o--|| METRIC : uses
    RUN ||--o{ REVIEW : receives
```

Das Diagramm zeigt die primäre Komponente eines Runs. Weitere Modelle, Promptversionen, Indizes und Simulatoren werden in einer Zuordnung `run_components(run_id, role, component_id, digest)` gespeichert. Eine Prediction kann mehrere Belege referenzieren. Den Katalog gemeinsam genutzter Belege über eine Zuordnungstabelle anbinden.

| Objekt | Pflichtfelder und Typen | Invarianten |
|---|---|---|
| DatasetManifest | id, revision, sha256, source_uri, license_ref, allowed_uses[], sensitivity, group_key, schema_rev | Herkunft und erlaubte Nutzung müssen geklärt sein |
| SplitManifest | id, dataset_digest, method, seed, partitions, exclusions, digest | Keine Gruppe in verschiedenen Partitionen |
| ComponentSpec | id, version, kind, entrypoint, digest, params, capabilities[], license_ref | Aufgelöste Konfiguration archivieren |
| Protocol | id, version, task, input_schema, label_schema, metric_specs[], budget, stop_rules | Keine nachträgliche Änderung beim Ergebnisvergleich |
| RunSpec | id, study_id, protocol_ref, components[], seed, split_ref, environment_ref, config_digest | ID für Ausführung, Fingerprint für Inhalt |
| Prediction | run_id, case_id, status, value, confidence, evidence_ids[], reason_code | Abstention hat leeren Wert und Grund, Erfolg hat wohldefinierten Wert |
| Evidence | id, source_snapshot, locator, extracted_at, valid_from, valid_to, relation | Locator verweist auf konkrete Passage, Region oder Zeitspanne |
| MetricSpec | name, version, unit, direction, population, aggregation, missing_policy | Grenzfälle und Nenner dokumentieren |
| Score | run_id, metric_ref, stratum, estimate, n, lower, upper, method | Fehlender Wert mit Grund, keine stillen Nullen |
| Artifact | id, uri, media_type, size_bytes, digest, access_class, retention | Vertraulichkeit des Ausgangsmaterials vererben |
| Review | artifact_digest, reviewer_role, decision, rationale, reviewed_at | Änderung am Dokument hebt Freigabe auf |

UTC-Zeitstempel in RFC 3339, lokale Rechtsdaten als Kalendertag mit Zuständigkeitsbereich, physikalische Größen immer mit Einheit. Konfidenz nur als Wahrscheinlichkeit kennzeichnen, wenn Ereignis, Referenzpopulation und Kalibrierung definiert sind. Geld in Minor Units oder Decimal, kein gerundeter Displaywert als Recheneingabe. Rohdaten, abgeleitete Tabellen und veröffentlichbare Zusammenfassungen getrennt speichern.

### Beispiel eines kleinen Studienplans

```json
{
  "schema_version": "1.0",
  "study_id": "lex-time-001",
  "protocol": "lex.temporal@1",
  "dataset": "fictional-sales@1",
  "split": "paired-families@1",
  "variants": [
    {"id": "hybrid", "retriever": "rrf@1", "temporal": false},
    {"id": "temporal", "retriever": "rrf@1", "temporal": true}
  ],
  "fixed": {"top_k": 5, "language": "de", "max_questions": 6},
  "seeds": [17, 29, 43],
  "primary": "applicable_version_accuracy@1",
  "resampling_unit": "case_family",
  "failure_policy": "keep_in_denominator",
  "network": "disabled"
}
```

Der Resolver ergänzt vor dem Start die tatsächlichen Hashes, Softwarestände und Datenrechte. Fehlende Auflösung beendet den Lauf. Die Trainingsseeds bestimmen die Wiederholungen. Bei deterministischen Regeln sind identische Wiederholungen keine zusätzliche Evidenz.

### Maschinenlesbares Minimalformat für Metriken

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": ["run_id", "metric", "n", "estimate", "status"],
  "properties": {
    "run_id": {"type": "string", "minLength": 1},
    "metric": {"type": "string", "pattern": "^[a-z_]+@[1-9][0-9]*$"},
    "n": {"type": "integer", "minimum": 0},
    "estimate": {"type": ["number", "null"]},
    "status": {"enum": ["ok", "undefined", "failed"]}
  },
  "if": {"properties": {"status": {"const": "ok"}}},
  "then": {"properties": {"estimate": {"type": "number"}, "n": {"minimum": 1}}},
  "else": {"properties": {"estimate": {"type": "null"}}}
}
```

Die vollständige Schemafamilie braucht zusätzlich Wertebereiche je Metrik, Strata, Intervallmethode und Fehlergründe. Zwischen `undefined` etwa bei fehlenden Positivfällen und einem technischen Fehler unterscheiden. Ein Importer validiert erst das Schema, dann Fremdschlüssel und domänenübergreifende Invarianten.

### Schnitte für API, CLI und MCP

| Operation | Schnittstelle | Semantik |
|---|---|---|
| Studie prüfen | `POST /v1/studies/validate` | Verweist auf bekannte Ressourcen, keine Trainingsausführung |
| Run starten | `POST /v1/runs` | Idempotency-Key pro Benutzer und Inhalt, 202 und Run-ID |
| Fortschritt | `GET /v1/runs/{id}/events` | SSE mit monotoner Sequenznummer und Resume |
| Unterbrechen | `POST /v1/runs/{id}/cancel` | Kooperativer Abbruch, keine Veröffentlichung halber Artefakte |
| Vergleichen | `POST /v1/comparisons` | Bei unpassenden Protokollen 409 mit Differenzliste |
| Freigeben | `POST /v1/reviews` | Digest, Rollenprüfung, Begründung und erwartete Revision |
| Bericht | `GET /v1/reports/{id}` | Nur autorisierte redigierte Ansicht, keine freien Dateipfade |

Die CLI ruft lokal dieselben Use Cases auf. Vorschlag für spätere Befehle ist `research validate study.json`, `research run study.json --offline` und `research compare A B`. MCP zunächst auf `list_protocols`, `get_run_summary` und `compare_runs` beschränken. Keine beliebigen Shell-Befehle, Datenbankabfragen oder Übergabe freier Server-URLs.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Validated
    Validated --> Queued
    Queued --> Running
    Running --> Scored
    Running --> Failed
    Running --> Cancelled
    Scored --> Reviewed
    Reviewed --> Published
    Reviewed --> Rejected
    Failed --> [*]
    Cancelled --> [*]
    Published --> [*]
    Rejected --> [*]
```

Ein Retry ist ein neuer Versuch mit `parent_run_id`. Pro Versuch gelten eigene Artefaktpfade. Beim Wiederaufnehmen müssen Eingaben, Checkpointversion und Zustände der Zufallsgeneratoren passen. Für teure Jobs einen Lease mit Ablaufzeit und Heartbeat nutzen.

### Adaptive Interviews als gemeinsames Modul

Beide Anwendungen führen ein unveränderliches Protokoll aus Frage, Antwort, Zeitpunkt, Herkunft und Korrekturen. Ein neuer Widerspruch ersetzt die alte Angabe nicht stillschweigend. Der aktuelle Stand entsteht durch eine versionierte Projektion. Antworten sind mehrwertig, beispielsweise angegeben, verneint, unbekannt, abgelehnt, nicht erhoben oder widersprüchlich.

Für vorhandene Evidenz $E$, Zielvariable $Y$, Frage $q$ und Antworten $a$ gilt

$$
IG(q)=H(Y\mid E)-\sum_a P(a\mid E,q)H(Y\mid E,q,a).
$$

Normalisierte Informationsgewinne, Relevanz, Aufwand und Sensibilität ergeben die optionale Rangfolge

$$
U(q)=\alpha IG(q)+\beta R(q)-\gamma C(q)-\delta S(q).
$$

1. Fachregeln prüfen Abbruch, Eskalation und obligatorische Fragen vor jeder Optimierung.
2. Bereits beantwortete, verweigerte oder nicht zulässige Fragen entfernen. Widersprüche dürfen eine explizite Klärungsfrage auslösen.
3. Antwortverteilungen aus Trainingsfällen oder einem dokumentierten Simulator schätzen. Fehlen diese, mit einer fachlichen Prioritätenliste beginnen.
4. Eine Frage mit Grund, auswählbaren Antworten und „unbekannt“ anzeigen. Freitext wird als Vorschlag zur Bestätigung strukturiert.
5. Bei Budgetende ungeklärte Pflichtmerkmale sichtbar ausgeben. Das System kann sich enthalten.
6. Im Benchmark alle Strategien dieselben verdeckten Fakten abfragen lassen. Der Antwortsimulator sieht das Goldlabel nur, wenn für die Simulation zwingend erforderlich. Das interviewende Modell sieht es nie.

Beispiel mit fiktiven Werten. Zwei Fragen erzielen 0,40 und 0,34 normierte Information. Bei Aufwand 0,8 und 0,1 sowie Gewicht 0,2 und sonst gleichen Werten erhält die zweite Frage 0,32 statt 0,24. Eine verpflichtende Sicherheitsfrage hat unabhängig davon Vorrang.

