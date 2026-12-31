## 12. Backlog und Veröffentlichung

### Empfohlene Implementierungsreihenfolge

```mermaid
flowchart TD
    K1["RK-01 Verträge"] --> K2["RK-02 Runner"]
    K2 --> L["LX-01 Rechtsstand"]
    K2 --> S["SY-01 Tabellen"]
    K2 --> D["DT-01 Simulator"]
    K2 --> M["MF-01 Medien"]
    L --> I["RK-04 Interview"]
    I --> C["CL-01 Patientenmodell"]
    S --> T["RK-03 Consumer-Tests"]
    L --> T
    T --> U["Gemeinsame Vergleichsansicht"]
```

### Epics mit direkt prüfbaren Ergebnissen

Jede Zeile ist eine Epic-Vorlage. Den Umfang in einzelne PRs für Vertrag und Fixtures, Baseline, Kandidat sowie Report zerlegen. Reihenfolge durch Abhängigkeiten, nicht durch künstliche Kalenderfristen steuern.

| ID | Abhängigkeit | Ergebnis | Akzeptanzkriterium |
|---|---|---|---|
| RK-01 | – | Manifest, Prediction, Score und Schemaexport | valide Beispiele akzeptiert, unbekannte Version und ungültige Kombinationen abgelehnt |
| RK-02 | RK-01 | Offline-Runner und Vergleich | Beispiel aus Kapitel 10 reproduziert, fehlende Paare blockiert |
| RK-03 | RK-02, LX-01, SY-01 | Wheel- und Consumer-Matrix | beide Consumer laufen ohne Checkout von ResearchKit, später alle fünf |
| RK-04 | LX-01, klinische Fixtures | Interviewzustand und Policies | gleiche Engine, getrennte Stoppregeln, verweigerte Frage nicht wiederholt |
| RK-05 | RK-02 | lokale Artefakte und MLflow-Adapter | gleicher Report mit deaktiviertem MLflow, Prüfsummen validiert |
| RK-06 | RK-03 | API und React-Vergleich | unvergleichbare Runs können nicht als Gewinnervergleich erscheinen |
| LX-01 | RK-02 | Normsnapshot und Stichtage | vor, am und nach Stichtag sowie unbekannt und fehlender Snapshot abgedeckt |
| LX-02 | LX-01 | BM25, RRF, Zeitfilter und Graph | L0 bis L4 auf identischen Familien, Mehrkosten sichtbar |
| LX-03 | LX-02, RK-04 | Fallinterview, Prüfmatrix und Gegenargumente | jede Schlussfolgerung belegt oder ausdrücklich offen |
| LX-04 | LX-03 | Vergleichsfälle und Outcome-Prüfung | unzureichende Kohorte sperrt Prozentangabe |
| CL-01 | RK-02, RK-04 | synthetischer Simulator und FHIR-Adapter | kein Zugriff auf zukünftige Beobachtungen, Referenzlabels isoliert |
| CL-02 | CL-01 | drei Fragepolitiken und Eskalation | gleiche Profile und Budgets, Pflichtfragenrecall und Abbruchquote ausgewiesen |
| CL-03 | CL-02 | Hypothesen und Befundprüfung | Negations-, Zeit- und Einheitenfehler erkannt, Review zwingend |
| CL-04 | CL-03 | optionale Signal- oder Bildspur | fehlende Modalität korrekt gekennzeichnet, keine erfundenen Befunde |
| DT-01 | RK-02 | Batterieumgebung und Replay | Bilanztests und deterministischer Reset bestehen |
| DT-02 | DT-01 | Preisregel, MPC und Oracle | gleicher Endzustand, Zukunftszugriff nur beim Oracle |
| DT-03 | DT-02 | SAC/PPO und Projektion | angeforderte sowie ausgeführte Aktion archiviert, Seeds separat |
| DT-04 | DT-03 | externer Szenarioadapter | neuer Wetterblock und Sensorausfall ohne verdeckte Datenlecks |
| MF-01 | RK-02 | Herkunftsgruppen und isolierter Import | Ableitungen nie in anderem Split, beschädigter Input kontrolliert beendet |
| MF-02 | MF-01 | Bild- und Audiobaselines | Fehler je Quelle, Codec und Sprache mit Nennern |
| MF-03 | MF-02 | Fusion, Abstention und C2PA | fehlende Provenienz ergibt allein kein Fake-Urteil |
| MF-04 | MF-03 | externe Übertragung und Claim-Check | unbekannte Generatorfamilie und unabhängige Inhaltsbewertung |
| SY-01 | RK-02 | Tabellensplits und reale Baseline | keine Zielbestandteile als Features, datumsgetrennter Test |
| SY-02 | SY-01 | Copula, CTGAN und Downstream-Vergleich | Generator sieht nur erlaubte Trainingsmenge, TRTR/TSTR separat |
| SY-03 | SY-02 | Stahlbild-Augmentation | Klassengewinn gegen gleich teures Resampling gemessen |
| SY-04 | SY-02 | Freigabeprüfung | ungeklärte Lizenz oder Kopien blockieren Datensatzexport |

### Beispiel eines einzelnen Issues

```yaml
id: LX-01-03
title: Select the applicable source snapshot or abstain
depends_on: [RK-01, RK-02]
labels: [scope:retrieval, type:feature, priority:high]
inputs: [case_date, verified_intervals, source_snapshot]
outputs: [version_id, reason_code, evidence_ids]
acceptance:
  - Boundary date selects the new half-open interval
  - Unknown date triggers a clarification request
  - Missing and overlapping versions fail closed
  - Contract and delivery dates remain distinct
tests: [before_cut, on_cut, unknown_date, missing_source, overlap]
artifacts: [predictions.jsonl, comparison.json, limitations.md]
```

**Arbeitsauftrag für Agenten.** Zuerst Issue, betroffene öffentliche Verträge und lokale AGENTS.md lesen. Akzeptanzkriterien in Tests umsetzen. Nur den betroffenen Adapter oder Use Case ändern. Keine Referenzlabels, Metrikdefinitionen oder Holdout-Schwellen zur Verbesserung eines Ergebnisses ändern. Am Ende Diff, durchgeführte Tests, Messwerte, negative Befunde und bekannte Grenzen zusammenfassen. Fachlich neue Annahmen als ADR kennzeichnen. Externe Veröffentlichungen getrennt freigeben.

### Definition of Done

- [ ] Frischer Clone startet eine dokumentierte CPU-Demo ohne privaten Schlüssel.
- [ ] Code, Modell, Daten, Split, Umgebung und Konfiguration sind versioniert.
- [ ] Baseline und Kandidat verwenden gleiche zulässige Informationen.
- [ ] Negativfälle, Abbruch, Speichergrenze und Versionsfehler sind getestet.
- [ ] Ergebnis mit Fallzahl, Streuung, Ausfällen, Hardware und Grenzen veröffentlicht oder als noch ungemessen markiert.
- [ ] Quellrechte, Modellbedingungen, Datenschutz und Freigabe der Beispieldaten dokumentiert.
- [ ] CI installiert das gebaute Paket und prüft Windows und Linux entsprechend der Unterstützungsmatrix.
- [ ] Migration und Rückfall auf die letzte funktionierende Version nachvollziehbar.
- [ ] Englisches README, Architekturdiagramm, kurze Demo, Datenkarte, Modellkarte und CITATION.cff aktuell.

### Releasebericht als Vorlage

| Variante | Protokoll und Split | n Gruppen | Primärwert und 95-%-Intervall | Δ zur Referenz | Abdeckung | p95 und VRAM | Entscheidung |
|---|---|---:|---|---|---|---|---|
| Referenz | einzutragen | – | ungemessen | – | – | – | offen |
| Kandidat | einzutragen | – | ungemessen | – | – | – | offen |

Keine erfundenen Beispielwerte als Projektergebnisse übernehmen. Für jedes veröffentlichte Ergebnis einen reproduzierbaren Aufruf und eine Ergebnisdatei verlinken. Die ursprüngliche beispielhafte Rangfolge von BM25 bis Neuro-Symbolic AI war rein illustrativ.

