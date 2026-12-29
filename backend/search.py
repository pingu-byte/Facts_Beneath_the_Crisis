"""RAGatouille search over the CrisisFACTS index, with event and source filters."""
from pathlib import Path
from threading import Lock

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / ".ragatouille/colbert/indexes/crisis_facts_index"
MAX_RESULTS = 1000
STORM = "CrisisFACTS-012"
NAMES = {
    "CrisisFACTS-004": ("Hurricane Florence", "Carolinas, September 2018"),
    "CrisisFACTS-009": ("Beirut Explosion", "Lebanon, August 2020"),
    STORM: ("Tennessee Derecho", "Nashville area, May 2020"),
    "CrisisFACTS-015": ("Kincade Fire", "Sonoma County, October 2019"),
}
# Spelling and grammar in the track's own question list, tidied for display and search.
FIXES = {
    "occured": "occurred",
    "rain-fall as": "rainfall has",
    "Have water supplied": "Have water supplies",
    "centres": "centers",
    "Are there goods needing delivered": "Are there goods that need delivering",
    "Where are people needing rescued": "Where do people need rescuing",
}


def tidy(question):
    for wrong, right in FIXES.items():
        question = question.replace(wrong, right)
    return question.strip().rstrip("?") + "?"


def load_index(path=INDEX):
    from ragatouille import RAGPretrainedModel  # slow to import, so only when it's needed

    return RAGPretrainedModel.from_index(str(path))


class SearchEngine:
    def __init__(self, rag=None):
        self.rag = rag or load_index()
        self.lock = Lock()  # RAGatouille changes shared settings on every search
        self.records = pd.DataFrame(
            {"doc_id": doc_id, "event": m["event"], "source_type": m["source"], "unix_timestamp": m["timestamp"]}
            for doc_id, m in self.rag.model.docid_metadata_map.items()
        )
        self.records["day"] = pd.to_datetime(self.records.unix_timestamp, unit="s").dt.strftime("%Y-%m-%d")

    def search(self, query, limit=10, events=(), sources=()):
        filters = {}
        if events or sources:
            keep = pd.Series(True, index=self.records.index)
            if events:
                keep &= self.records.event.isin(events)
            if sources:
                keep &= self.records.source_type.isin(sources)
            ids = self.records.doc_id[keep].tolist()
            if not ids:
                return []
            # RAGatouille ranks only these documents. The original app filtered after
            # cutting to the limit, so a filtered search could come back empty.
            filters["doc_ids"] = ids
            limit = min(limit, len(ids))
        with self.lock:
            found = self.rag.search(query, k=limit, **filters)
        return [self.result(r) for r in found]

    @staticmethod
    def result(found):
        meta = found["document_metadata"]
        day = pd.Timestamp(meta["timestamp"], unit="s").strftime("%Y-%m-%d")
        return {
            "content": found["content"],
            "score": round(float(found["score"]), 2),
            "rank": found["rank"],
            "document_id": found["document_id"],
            "document_metadata": {"rating": None, **meta, "day": day},
        }

    def about(self):
        """Everything the page needs before the first search."""
        asked = pd.read_parquet(ROOT / "queries/event_queries.parquet")
        events = []
        for event, group in self.records.groupby("event"):
            name, where = NAMES.get(event, (event, ""))
            questions = asked[asked.event_id == event].text.map(tidy).drop_duplicates().tolist()
            days = group.groupby(["day", "source_type"]).size()
            events.append({
                "id": event, "name": name, "where": where, "questions": questions,
                "sources": group.source_type.value_counts().to_dict(),
                "days": [{"day": d, "source": s, "count": int(n)} for (d, s), n in days.items()],
            })
        return {"records": len(self.records), "events": events}
