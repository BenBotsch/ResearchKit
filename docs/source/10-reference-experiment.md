## 10. Ausführbarer Referenzversuch

Der folgende Python-Block ist eine eigenständige Datei `demo.py` für Python 3.12 ohne externe Pakete. Er prüft anhand erfundener Regeln die technische Mechanik eines zeitabhängigen Retrievers. Er bildet weder deutsches Recht noch eine produktionsfähige Benchmark-Plattform ab. Die Komponenten erhalten keine Goldlabels. Der Scorer zählt fehlende Antworten als nicht gelöst und berichtet zusätzlich die Abdeckung. Resampling erfolgt auf Grundfällen. Die winzige Testmenge demonstriert nur die Mechanik.

```python
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from random import Random
from typing import Protocol
import json

@dataclass(frozen=True)
class Query:
    key: str
    family: str
    at: date | None

@dataclass(frozen=True)
class Version:
    key: str
    start: date
    end: date | None

class Retriever(Protocol):
    def predict(self, q: Query, corpus: tuple[Version, ...]) -> str | None: ...

class Latest:
    def predict(self, q, corpus):
        if not corpus or q.at is None:
            return None
        return max(corpus, key=lambda x: x.start).key

class Temporal:
    def predict(self, q, corpus):
        if q.at is None:
            return None
        matches = [v.key for v in corpus if v.start <= q.at
                   and (v.end is None or q.at < v.end)]
        return matches[0] if len(matches) == 1 else None

def digest(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"),
                     allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()

def evaluate(model: Retriever, queries, corpus, labels):
    ids = [q.key for q in queries]
    if not ids or len(ids) != len(set(ids)) or set(ids) != set(labels):
        raise ValueError("case mismatch")
    rows = []
    for q in queries:
        try:
            value = model.predict(q, corpus)
            if value is not None and value not in {v.key for v in corpus}:
                raise ValueError("unknown source")
            status = "abstain" if value is None else "ok"
        except (ValueError, TimeoutError):
            value, status = None, "failed"
        rows.append({"id": q.key, "group": q.family, "status": status,
                     "value": value,
                     "hit": int(status == "ok" and value == labels[q.key])})
    return rows

def compare(a, b, seed=17, draws=2000):
    def index(rows):
        out = {r["id"]: r for r in rows}
        if len(out) != len(rows) or not out:
            raise ValueError("duplicate or empty")
        return out
    left, right = index(a), index(b)
    if left.keys() != right.keys():
        raise ValueError("unpaired")
    groups = {}
    for key in sorted(left):
        x, y = left[key], right[key]
        if x["group"] != y["group"]:
            raise ValueError("group mismatch")
        groups.setdefault(x["group"], []).append(y["hit"] - x["hit"])
    means = [sum(v) / len(v) for v in groups.values()]
    n = len(means)
    if n < 2 or draws < 100:
        raise ValueError("insufficient groups or draws")
    rng = Random(seed)
    boot = sorted(sum(rng.choices(means, k=n)) / n for _ in range(draws))
    return {"groups": n, "macro_delta": sum(means) / n,
            "bootstrap95": [boot[int(.025 * draws)], boot[int(.975 * draws)]]}

def main():
    cut = date(2024, 1, 1)
    corpus = (Version("old", date(2020, 1, 1), cut), Version("new", cut, None))
    qs = [Query("a1", "a", date(2023, 12, 31)), Query("a2", "a", cut),
          Query("b1", "b", date(2022, 1, 1)), Query("c1", "c", cut)]
    gold = {"a1": "old", "a2": "new", "b1": "old", "c1": "new"}
    a = evaluate(Latest(), qs, corpus, gold)
    b = evaluate(Temporal(), qs, corpus, gold)
    assert Temporal().predict(Query("x", "x", None), corpus) is None
    assert Temporal().predict(qs[1], corpus + (corpus[1],)) is None
    assert sum(r["hit"] for r in a) == 2
    assert sum(r["hit"] for r in b) == 4
    result = compare(a, b)
    assert result["macro_delta"] == 0.5
    for name, rows in (("latest", a), ("temporal", b)):
        result[name] = {"hit_rate": sum(r["hit"] for r in rows) / len(rows),
                        "coverage": sum(r["status"] == "ok" for r in rows) / len(rows),
                        "digest": digest(rows)}
    print(json.dumps(result, sort_keys=True))

if __name__ == "__main__":
    main()
```

Ausführen unter Windows mit `python demo.py`, unter Linux mit `python3 demo.py`. Erwartet sind zwei bzw. vier Treffer bei vier Aufgaben, jeweils volle Abdeckung und eine nach Familien gemittelte Differenz von 0,5. Familie A trägt 0,5, B trägt 1 und C trägt 0 bei. Das Intervall bei drei Gruppen ist für eine Wirksamkeitsaussage unzureichend. Die Prüfsumme über Ergebniszeilen ist kein Signaturnachweis.

**Schritt zur produktiven Implementierung.** Query, Version und Temporal verbleiben im juristischen Repo. Die Paarprüfung, Samensteuerung, Gruppenstatistik und Ergebnisprotokolle mit generischen Typen nach ResearchKit überführen. Ein isolierter Scorer erhält erst nach erfolgreicher Abgabe die Referenzlabels. Im Beispiel ist die Trennung eine Funktionsgrenze innerhalb desselben Prozesses. Für echte Holdouts eigene Prozesse, getrennte Dateirechte und unveränderliche Vorhersageartefakte verwenden.

### Datenbankkern für ein lokales Experiment

```sql
CREATE TABLE runs (
  run_id TEXT PRIMARY KEY,
  study_id TEXT NOT NULL,
  protocol_digest TEXT NOT NULL,
  split_digest TEXT NOT NULL,
  component_digest TEXT NOT NULL,
  seed INTEGER NOT NULL,
  attempt INTEGER NOT NULL CHECK (attempt > 0),
  state TEXT NOT NULL,
  UNIQUE(study_id, protocol_digest, split_digest, component_digest, seed, attempt)
);
CREATE TABLE predictions (
  run_id TEXT NOT NULL REFERENCES runs(run_id),
  case_id TEXT NOT NULL,
  group_id TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('ok','abstain','failed')),
  value_json TEXT,
  reason_code TEXT,
  PRIMARY KEY(run_id, case_id),
  CHECK ((status = 'ok' AND value_json IS NOT NULL)
      OR (status <> 'ok' AND value_json IS NULL AND reason_code IS NOT NULL))
);
```

Für diesen Ausschnitt umfasst `component_digest` die aufgelöste Strategie einschließlich Konfiguration und Umgebung. Bei SQLite Fremdschlüssel pro Verbindung aktivieren. Vor Freigabe mit dem Splitmanifest abgleichen, ob alle erwarteten Fälle genau einmal vorliegen. Das SQL erzwingt keine gültige JSON-Struktur. Diese Prüfung übernimmt die Vertragsschicht.

