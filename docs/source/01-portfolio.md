## 1. Portfolio und Prioritäten

### Was bereits vorhanden ist

Grundlage sind die im Gespräch geprüfte [öffentliche Repository-Liste](https://github.com/BenBotsch?tab=repositories), das [Profil-README](https://github.com/BenBotsch) und Stichproben der Projektbeschreibungen. Es gab keinen vollständigen Code-Audit. Die folgenden Resultate sind Selbstangaben des Portfolios, keine neuen Replikationen.

| Bestehendes Repo | Sichtbarer Nachweis | Übernahme in die neuen Projekte |
|---|---|---|
| [GraphRAGLab](https://github.com/BenBotsch/GraphRAGLab) | SciFact nDCG@10 von 0,668 auf 0,698 durch hybride Suche, kein ausgewiesener Zusatznutzen des Schlüsselwortgraphen | Retriever-Port, gepaarte Vergleiche, Zitatprüfung. Fachgraph separat testen |
| [ReviewGate](https://github.com/BenBotsch/ReviewGate) | LangGraph, explizite Freigabe vor Änderungen | Prüfstatus, Änderungsdiff und Freigabe an Artefaktversion binden |
| [VoiceDesk](https://github.com/BenBotsch/VoiceDesk) | 44 von 49 Texteingaben gegenüber 26 bei alleiniger Modellentscheidung, unter starkem Rauschen 25 | Strukturierte Extraktion, verbindliche Regeln, Tests bei Störungen |
| [MathLab](https://github.com/BenBotsch/MathLab) | Lean 4, MCP, React, pgvector, Tracing. 24/24 gegenüber 4/24 Versuchen bei 12 elementaren Aufgaben | Vorschlag und unabhängige Prüfung trennen. Formale Beweise nicht mit fachlicher Plausibilität gleichsetzen |
| [SurfaceDefectInspection](https://github.com/BenBotsch/SurfaceDefectInspection) | NEU-DET, HOG/SVM gut 60 %, ResNet18 über 99 % auf 180 Testbildern, ONNX und C++ | Downstream-Test für synthetische Bilder, neue schwierige Testgruppen wegen Deckeneffekt |
| [PredictiveMaintenanceMLOps](https://github.com/BenBotsch/PredictiveMaintenanceMLOps) | PR-AUC 0,882, 37 von 51 Ausfällen bei zwei Fehlalarmen | MLflow, Promotion, Drift, Referenzmodell |
| [RemoteSensingVQA](https://github.com/BenBotsch/RemoteSensingVQA) | Qwen2-VL mit LoRA von 49,4 % auf 82,2 %, Mehrheitsklasse 57,5 % | Kleine Modelle, bildblinde Kontrollgruppe, Ressourcenprotokoll |
| [FigureKit](https://github.com/BenBotsch/FigureKit) | Einheitliche wissenschaftliche Grafiken | Als eigenes Paket behalten, in Reports optional einbinden |
| [MLOpsTemplate](https://github.com/BenBotsch/MLOpsTemplate) | Training, Registry, API | Initiales Projektgerüst |
| [AgenticEngineeringTemplate](https://github.com/BenBotsch/AgenticEngineeringTemplate) | Agentenregeln und Reviews | Gemeinsame Arbeitsregeln, projektspezifische Verbote |
| [UniversalProjectTemplate](https://github.com/BenBotsch/UniversalProjectTemplate) | Governance und CI | Startdateien, Issue-Vorlagen |
| [DockerPlayground](https://github.com/BenBotsch/DockerPlayground) | Reproduzierbare C++-Builds | Optionale native Inferenz |
| [ConanPlayground](https://github.com/BenBotsch/ConanPlayground) | Conan 2, Lockfiles | Native Abhängigkeiten |
| [Maschinelles-Lernen](https://github.com/BenBotsch/Maschinelles-Lernen) | Lehrbuchbeispiele | Verständliche Baselines und Didaktik |
| [BenBotsch](https://github.com/BenBotsch/BenBotsch) | Profil, Bücher und Portfolio | Ergebnisse und Demo-Einstiege kuratieren |

Die größte Chance liegt bei **überprüfbaren Entscheidungen unter Unsicherheit**. Die fünf Anwendungen machen dabei unterschiedliche Fehler sichtbar. Eine falsche Gesetzesfassung, ein erfundener klinischer Befund, ein unzulässiger Speicherzustand, eine falsche Manipulationswarnung und ein synthetisches Duplikat brauchen jeweils eigene Prüfungen.

| Reihenfolge | Erste veröffentlichbare Frage | Primärer Vergleich | Wichtigste neue Kompetenz |
|---|---|---|---|
| 1 · LexReason | Wann ist der historische Rechtsstand entscheidend? | Hybrid vs. Hybrid mit Gültigkeit und Übergangsregeln | Wissensmodellierung |
| 2 · SyntheticDataLab | Lohnt sich zusätzliche Synthese bei wenigen echten Trainingsdaten? | Gleiches Lernbudget mit und ohne Synthese | Generative Modelle, Datenqualität |
| 3 · DigitalTwinRL | Wann spart eine gelernte Strategie gegenüber MPC Kosten? | Regel, MPC, SAC bei gleicher Information | Dynamische Systeme und RL |
| 4 · ClinicalReasoningLab | Welche Rückfrage vermeidet die meisten Auslassungen? | Fester Fragebogen vs. adaptive Auswahl | Klinikdaten, aktive Informationsgewinnung |
| 5 · MediaForensicsLab | Bleibt ein Detektor bei unbekannten Generatoren zuverlässig? | Einzelsignale vs. kalibrierte Fusion | Audio, Video und Domänenwechsel |

Diese Reihenfolge priorisiert zunächst zwei sehr unterschiedliche Nutzer des gemeinsamen Codes. Die fachliche Vorbereitung der klinischen Referenzfälle kann früh beginnen. Bei Schwerpunkt Industrie DigitalTwinRL vorziehen.

