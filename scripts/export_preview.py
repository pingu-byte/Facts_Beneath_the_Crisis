"""Write the data files that let the page run without a server.

RAGatouille can't run inside a plain web page, so this saves its ColBERT rankings for the track's
questions. Anything else typed into the preview uses a keyword search.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.search import SearchEngine  # noqa: E402

PER_SOURCE = 50  # kept for each source, so any mix of source filters still ranks correctly


def main(out):
    engine = SearchEngine()
    about = engine.about()
    collection = engine.rag.model.collection
    passage = {doc_id: p for p, doc_id in engine.rag.model.pid_docid_map.items()}
    row = {doc_id: i for i, doc_id in enumerate(engine.records.doc_id)}
    out.mkdir(parents=True, exist_ok=True)
    ranked = {}
    for event in about["events"]:
        for question in [event["name"], *event["questions"]]:
            found = [
                r for source in event["sources"]
                for r in engine.search(question, PER_SOURCE, [event["id"]], [source])
            ]
            found.sort(key=lambda r: -r["score"])
            ranked[f"{event['id']}|{question}"] = [[row[r["document_id"]], r["score"]] for r in found]
    metadata = engine.rag.model.docid_metadata_map
    lines = [
        json.dumps(
            [r.doc_id, r.event, collection[passage[r.doc_id]], r.source_type, r.unix_timestamp, r.day,
             metadata[r.doc_id]["rating"]],
            ensure_ascii=False,
        )
        for r in engine.records.itertuples()
    ]
    (out / "records.json").write_text("[\n" + ",\n".join(lines) + "\n]")
    (out / "ranked.json").write_text(json.dumps(ranked))
    (out / "about.json").write_text(json.dumps(about, ensure_ascii=False))
    for path in out.glob("*.json"):
        print(path, f"{path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
