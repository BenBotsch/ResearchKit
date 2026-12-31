## 13. Forschungsregister und Anschlussprojekte

### Aktualisierung ohne Verlust historischer Vergleichbarkeit

Monatlich neue Arbeiten aus arXiv, ACL Anthology, OpenReview, Fachzeitschriften, Modellkarten und offiziellen Projektreleases sichten. Geänderte Gesetzesquellen bei einem späteren Aktualitätsversprechen häufiger auf erlaubtem Weg prüfen. Jeder Bericht nennt den letzten erfolgreich verifizierten Quellenstand. Eine fehlgeschlagene Synchronisation sichtbar markieren. Kein automatisches Umschalten auf einen neuen Stand.

| Registerfeld | Beispiel oder Regel |
|---|---|
| paper_id, revision, URL | stabile DOI oder arXiv-ID samt tatsächlich geprüfter Version |
| status | Preprint, begutachtete Veröffentlichung, offizielle Dokumentation, eigener Versuch |
| claim und task | konkrete widerlegbare Aussage für genau eine Aufgabe |
| code, weights, data | getrennte Verfügbarkeit, Herkunft, Lizenz, Zugang und Hash |
| protocol_match | gleiche Population, Splits, Informationslage, Metrik und Budget? |
| reproduction | ausstehend, teilweise, reproduziert, widersprüchlich oder blockiert |
| decision | übernehmen, als Alternative behalten, erneut prüfen oder verwerfen |
| revisit | Auslöser wie neue Gewichte, neuer Datensatz, Fehlerkorrektur oder Lizenzänderung |

Die in den Fachkapiteln verlinkten arXiv-Einträge sind Forschungsbeiträge. Veröffentlichungsstatus und Reproduzierbarkeit einzeln bewerten. Eine Publikation allein garantiert weder offene Gewichte noch weiterverteilbare Daten. Alle Links sind Rechercheeinstiege. Vor einer automatisierten Pipeline Zugänglichkeit, aktuelle Nutzungsrechte und konkrete Revision je Quelle fixieren.

### Weiterführende Methoden aus dem Portfolio-Gespräch

| Richtung | Sinnvoller nächster Versuch | Anschluss |
|---|---|---|
| CausalDiscoveryLab | synthetische kausale Graphen mit bekannter Intervention, PC, GES, NOTEARS, DoWhy, Double ML, [InterveneBench](https://arxiv.org/abs/2603.15542) | DigitalTwinRL |
| ContinualLearningLab | Split CIFAR mit EWC, Replay, DER++, Adaptern. Vergessen und Speicherbudget messen | SyntheticDataLab |
| AgentReliabilityLab | Single Agent, ReAct, Plan-and-Execute und Supervisor bei gleicher Toolmenge, [τ-bench](https://arxiv.org/abs/2406.12045) | Interviews und ReviewGate |
| PhysicalAILab | PushT, Behavior Cloning, Diffusion Policy und [SmolVLA-Vergleich](https://arxiv.org/abs/2612.05650) | DigitalTwinRL |
| EnergyForecastLab | Walk-forward-Prognose mit saisonaler Baseline und Chronos-2 | DigitalTwinRL |
| ScientificMLLab | Feder-Masse-Dämpfer, SINDy, PINN, Neural ODE und Fourier Neural Operator bei wenigen Messungen | DigitalTwinRL |
| FederatedHealthAI | simulierte Kliniken, FedAvg und FedProx mit Flower, [FL-MedSegBench](https://arxiv.org/abs/2603.11659) | ClinicalReasoningLab |
| ResearchReplicationAgent | ausgewählte reproduzierbare ML-Experimente mit [PaperBench](https://arxiv.org/abs/2504.01848) als Orientierung | ResearchKit |
| UncertaintyLab | Kalibrierung, selektive Klassifikation und Verteilungswechsel | zunächst Paket in ResearchKit |
| FairDecisionLab | Fehlerquoten und Kalibrierung bei ausreichend großen Gruppen, Fairlearn | alle personenbezogenen Anwendungsfelder |
| EconomicSimulationLab | Mesa, Monte Carlo und kausale Sensitivität politischer Szenarien | DigitalTwinRL |
| UrbanIntelligence | Satellitenbildfolgen, Hitzeinseln, Überschwemmungen und Stadtentwicklung | RemoteSensingVQA |
| LocalInferenceLab | Quantisierung, Knowledge Distillation, Routing und Energie je erfolgreicher Aufgabe | alle Labs |
| StreamingMLPlatform | zeitliche Drift, inkrementelle Verarbeitung und Replay | Betriebsadapter |
| AutonomousResearchLab | begrenzte Experimente mit explizitem Budget und unabhängiger Prüfung | MathLab und ResearchKit |

Weitere Ideen für spätere Issues sind AIJudgeBenchmark, HumanVsAI, MemoryAgentLab, SmallModelLab, ExplainableVision, ModelCollapseLab, UrbanHeatAI, DisasterVision, WasteSortingAI, BiodiversityAI, NoiseRobustSpeech, AIResourceMonitor, MultilingualReasoning, KnowledgeEditingLab, DataQualityAgent, DocumentIntelligence, ScientificAnomalyDetection, AlgorithmDiscoveryLab, AIModelRouter und SelfHealingML. Zunächst als einzelne Experimente in den passenden Labs führen. Ein eigenes Repository lohnt sich bei eigenständiger Fragestellung, Nutzerschaft und Releasezyklus.

### Präsentation auf GitHub

Die bisherigen Pins Maschinelles-Lernen, AgenticEngineeringTemplate, FigureKit, GraphRAGLab, PredictiveMaintenanceMLOps und SurfaceDefectInspection zeigen bereits Breite. Nach validierten Releases als mögliche Auswahl LexReason, ClinicalReasoningLab, DigitalTwinRL, SurfaceDefectInspection, PredictiveMaintenanceMLOps und MathLab verwenden. Für eine Rolle in Medien-KI MediaForensicsLab, für Data Engineering SyntheticDataLab gezielt einwechseln. Die Fachbücher und alle Projekte bleiben in der Übersicht sichtbar.

Vorschlag für das englische Profil nach Umsetzung:

> I build and evaluate AI systems for real-world engineering problems. My projects compare classical methods with modern models under reproducible conditions, with a focus on evidence, uncertainty and deployment costs.

**Die erste gemeinsame Veröffentlichung ist gelungen, wenn ein Besucher nach einem frischen Clone eine Baseline und einen Kandidaten vergleichen, einen Fehler bis zu seinen Eingabedaten zurückverfolgen und ein drittes Verfahren hinzufügen kann, ohne die Auswertungslogik umzuschreiben.**
