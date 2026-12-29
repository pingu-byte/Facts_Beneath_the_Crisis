"""Does ColBERT find better answers than a plain keyword search? Measured with MLflow.

    python experiments/compare_search.py label   # you judge the results (about 10 minutes)
    python experiments/compare_search.py run     # score both searches and log them to MLflow

Both searches answer the same questions about the same event. In `label`, their top 5 results
are mixed together and shown without saying which search found them, so the judging is fair.
"""
import csv
import os
import random
import statistics
import sys
import time
from pathlib import Path 

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.search import NAMES, SearchEngine  # noqa: E402

LABELS = ROOT / "experiments/labels.csv"
TOP = 5  # results judged per question
REPEATS = 5  # timed searches per question
QUESTIONS = [
    ("CrisisFACTS-004", "What areas are being evacuated?"),
    ("CrisisFACTS-004", "How much rainfall has occurred?"),
    ("CrisisFACTS-004", "What shelters are open?"),
    ("CrisisFACTS-009", "How many people have been killed?"),
    ("CrisisFACTS-009", "What goods are being requested?"),
    ("CrisisFACTS-009", "Where has building or infrastructure damage occurred?"),
    ("CrisisFACTS-012", "What areas are without power?"),
    ("CrisisFACTS-012", "What are the wind speeds?"),
    ("CrisisFACTS-012", "What roads are blocked / closed?"),
    ("CrisisFACTS-015", "What is the fire containment level?"),
    ("CrisisFACTS-015", "How many firefighters are active?"),
    ("CrisisFACTS-015", "Where have homes been damaged or destroyed?"),
]
COMMON = set("a an and are as at be been being by do for from had has have how in is it many much "
             "of on or that the their there to was were what when where which who will with".split())


def make_searches(engine):
    """Two functions that take (event, question) and return [(doc_id, text), ...]."""
    from nltk.stem import PorterStemmer
    from rank_bm25 import BM25Okapi

    stem = PorterStemmer().stem
    texts = {i: engine.rag.model.collection[p] for p, i in engine.rag.model.pid_docid_map.items()}

    def words(text):
        cleaned = "".join(c if c.isalnum() else " " for c in text.lower())
        return [stem(w) for w in cleaned.split() if w not in COMMON]

    ids = engine.records.groupby("event").doc_id.apply(list).to_dict()
    bm25 = {event: BM25Okapi([words(texts[i]) for i in ids[event]]) for event in ids}

    def keyword(event, question):
        scores = bm25[event].get_scores(words(question))
        best = scores.argsort()[::-1][:TOP]
        return [(ids[event][i], texts[ids[event][i]]) for i in best]

    def colbert(event, question):
        found = engine.search(question, TOP, events=[event])
        return [(r["document_id"], r["content"]) for r in found]

    return {"keyword": keyword, "colbert": colbert}


def read_labels():
    if not LABELS.exists():
        return {}
    with LABELS.open(newline="", encoding="utf-8") as f:
        return {(r["event"], r["question"], r["doc_id"]): int(r["relevant"]) for r in csv.DictReader(f)}


def label(searches):
    labels = read_labels()
    todo = []
    for event, question in QUESTIONS:
        pool = {doc: text for search in searches.values() for doc, text in search(event, question)}
        docs = [(doc, text) for doc, text in sorted(pool.items()) if (event, question, doc) not in labels]
        random.Random(question).shuffle(docs)
        todo += [(event, question, doc, text) for doc, text in docs]
    print("\nDoes each result answer the question? y = yes, n = no, q = stop (your answers are saved).")
    new_file = not LABELS.exists()
    with LABELS.open("a", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        if new_file:
            out.writerow(["event", "question", "doc_id", "relevant", "text"])
        for n, (event, question, doc, text) in enumerate(todo, 1):
            print(f"\n[{n} of {len(todo)}] {NAMES[event][0]}: {question}\n    {text}")
            answer = ""
            while answer not in ("y", "n", "q"):
                answer = input("    y/n/q: ").strip().lower()
            if answer == "q":
                return print("Stopped. Run label again to carry on.")
            out.writerow([event, question, doc, int(answer == "y"), text])
            f.flush()
    print("\nAll judged. Next: python experiments/compare_search.py run")


def run(searches, records):
    os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")  # no usage reports
    import mlflow

    labels = read_labels()
    results = {name: [(e, q, search(e, q)) for e, q in QUESTIONS] for name, search in searches.items()}
    missing = sum((e, q, doc) not in labels for rows in results.values() for e, q, found in rows for doc, _ in found)
    if missing:
        sys.exit(f"{missing} results aren't judged yet. Run: python experiments/compare_search.py label")

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment("crisis-search")
    for name, search in searches.items():
        times = []
        for event, question in QUESTIONS * REPEATS:
            started = time.perf_counter()
            search(event, question)
            times.append((time.perf_counter() - started) * 1000)
        table = {"event": [], "question": [], "precision_at_5": []}
        for event, question, found in results[name]:
            table["event"].append(NAMES[event][0])
            table["question"].append(question)
            table["precision_at_5"].append(sum(labels[event, question, doc] for doc, _ in found) / TOP)
        metrics = {
            "precision_at_5": statistics.mean(table["precision_at_5"]),
            "median_ms": statistics.median(times),
            "slowest_ms": max(times),
        }
        with mlflow.start_run(run_name=name):
            mlflow.log_params({
                "search": name,
                "model": "colbert-ir/colbertv2.0" if name == "colbert" else "BM25",
                "records": records, "questions": len(QUESTIONS), "results_per_question": TOP,
            })
            mlflow.log_metrics(metrics)
            mlflow.log_table(table, "per_question.json")
            mlflow.log_artifact(str(LABELS))
        print(name, {k: round(v, 2) for k, v in metrics.items()})


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in ("label", "run"):
        sys.exit(__doc__)
    engine = SearchEngine()
    searches = make_searches(engine)
    for search in searches.values():
        search(*QUESTIONS[0])  # the first search is slow while things load, so it isn't timed
    label(searches) if command == "label" else run(searches, len(engine.records))
