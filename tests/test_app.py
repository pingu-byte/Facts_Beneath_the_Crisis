from types import SimpleNamespace

import pytest

from app import create_app
from backend.search import INDEX, SearchEngine, tidy

ROWS = {
    "a": ("CrisisFACTS-004", "roads closed", "News", 1536600000, None),
    "b": ("CrisisFACTS-004", "roads flooded", "Reddit", 1536600000, None),
    "c": ("CrisisFACTS-004", "cats", "Reddit", 1536700000, None),
    "d": ("CrisisFACTS-009", "roads", "Extracted fact", 1596499200, 1.0),
}


class FakeRAG:
    """Stands in for RAGatouille: same call and result shape, scored by shared words."""

    def __init__(self):
        keys = ["event", "text", "source", "timestamp", "rating"]
        self.rows = {doc_id: dict(zip(keys, row)) for doc_id, row in ROWS.items()}
        self.model = SimpleNamespace(docid_metadata_map={
            doc_id: {k: v for k, v in row.items() if k != "text"} for doc_id, row in self.rows.items()
        })

    def search(self, query, k=10, doc_ids=None):
        wanted = set(query.split())
        pool = [(len(wanted & set(self.rows[i]["text"].split())), i) for i in doc_ids or self.rows]
        pool.sort(key=lambda pair: -pair[0])
        return [
            {"content": self.rows[i]["text"], "score": float(score), "rank": rank, "document_id": i,
             "passage_id": 0, "document_metadata": self.model.docid_metadata_map[i]}
            for rank, (score, i) in enumerate(pool[:k], 1)
        ]


@pytest.fixture
def client():
    return create_app(SearchEngine(FakeRAG())).test_client()


def ids(response):
    return [r["document_id"] for r in response.get_json()["results"]]


def test_best_match_comes_first(client):
    response = client.post("/search", json={"query": "roads closed", "limit": 2})
    assert ids(response)[0] == "a"
    assert [r["rank"] for r in response.get_json()["results"]] == [1, 2]
    assert response.get_json()["results"][0]["score"] == 2.0


def test_source_filter_applies_before_the_limit(client):
    # The original app cut to the limit first, so this search came back empty.
    response = client.post("/search", json={"query": "roads closed", "limit": 1, "sources": ["Reddit"]})
    assert ids(response) == ["b"]


def test_event_filter(client):
    response = client.post("/search", json={"query": "roads", "events": ["CrisisFACTS-009"]})
    assert ids(response) == ["d"]
    assert response.get_json()["results"][0]["document_metadata"]["rating"] == 1.0


def test_filter_with_no_records_is_empty(client):
    assert ids(client.post("/search", json={"query": "roads", "sources": ["Facebook"]})) == []


@pytest.mark.parametrize("body", [
    None, [], {"query": ""}, {"query": "  "}, {"query": 5}, {"query": "roads", "limit": 0},
    {"query": "roads", "limit": 1001}, {"query": "roads", "limit": "10"}, {"query": "roads", "sources": "News"},
])
def test_bad_requests_get_a_clear_error(client, body):
    response = client.post("/search", json=body)
    assert response.status_code == 400
    assert response.get_json()["error"]


def test_about_lists_events_with_their_questions(client):
    events = client.get("/api/about").get_json()["events"]
    assert [e["name"] for e in events] == ["Hurricane Florence", "Beirut Explosion"]
    assert "What areas are being evacuated?" in events[0]["questions"]
    assert events[0]["sources"] == {"Reddit": 2, "News": 1}


def test_question_wording_is_tidied():
    assert tidy("How much rain-fall as occured") == "How much rainfall has occurred?"


@pytest.mark.skipif(not INDEX.exists(), reason="the search index hasn't been built")
def test_real_index_search_and_filters():
    engine = SearchEngine()
    results = engine.search("What roads are closed?", 20, ["CrisisFACTS-004"], ["Twitter"])
    assert len(results) == 20
    assert {r["document_metadata"]["source"] for r in results} == {"Twitter"}
    assert [r["score"] for r in results] == sorted((r["score"] for r in results), reverse=True)
    assert "closed" in results[0]["content"].lower()
