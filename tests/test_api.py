from fastapi.testclient import TestClient

from app.main import app
from dcv.queries import get_ancestry_by_uid


class FakeRecord(dict):
    def data(self):
        return dict(self)


class FakeTx:
    def __init__(self, records):
        self.records = [FakeRecord(record) for record in records]
        self.last_query = None
        self.last_params = None

    def run(self, query, **params):
        self.last_query = query
        self.last_params = params
        return self.records


class FakeSession:
    def __init__(self, records):
        self.records = records

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute_read(self, query_fn, *args):
        tx = FakeTx(self.records)
        return query_fn(tx, *args)


class FakeDriver:
    def __init__(self, records):
        self.records = records

    def session(self):
        return FakeSession(self.records)


class FakeDbConn:
    def __init__(self, records):
        self.driver = FakeDriver(records)


def test_single_word_ancestry_by_uid_returns_standardized_graph_json(monkeypatch):
    """The single-word mode can retrieve one exact sense's ancestry as graph JSON."""
    rows = [
        {
            "source_id": "ine-pro::*b╩░r├⌐hΓéét─ôr",
            "source_word": "*b╩░r├⌐hΓéét─ôr",
            "source_lang": "ine-pro",
            "target_id": "gem-pro::*br┼ì├╛─ôr",
            "target_word": "*br┼ì├╛─ôr",
            "target_lang": "gem-pro",
            "edge_type": "VERTICAL_EDGE",
            "template_json": '{"name":"inh"}',
        },
        {
            "source_id": "gem-pro::*br┼ì├╛─ôr",
            "source_word": "*br┼ì├╛─ôr",
            "source_lang": "gem-pro",
            "target_id": "en::brother#Noun",
            "target_word": "brother",
            "target_lang": "en",
            "edge_type": "VERTICAL_EDGE",
            "template_json": '{"name":"inh"}',
        },
    ]
    monkeypatch.setattr("app.main.db_conn", FakeDbConn(rows))

    response = TestClient(app).get("/api/ancestry/by-uid", params={"uid": "en::brother#Noun"})

    assert response.status_code == 200
    data = response.json()
    assert data == {
        "nodes": [
            {"id": "ine-pro::*b╩░r├⌐hΓéét─ôr", "word": "*b╩░r├⌐hΓéét─ôr", "lang": "ine-pro"},
            {"id": "gem-pro::*br┼ì├╛─ôr", "word": "*br┼ì├╛─ôr", "lang": "gem-pro"},
            {"id": "en::brother#Noun", "word": "brother", "lang": "en"},
        ],
        "links": [
            {
                "source": "ine-pro::*b╩░r├⌐hΓéét─ôr",
                "target": "gem-pro::*br┼ì├╛─ôr",
                "label": "VERTICAL_EDGE",
                "template": '{"name":"inh"}',
            },
            {
                "source": "gem-pro::*br┼ì├╛─ôr",
                "target": "en::brother#Noun",
                "label": "VERTICAL_EDGE",
                "template": '{"name":"inh"}',
            },
        ],
    }


def test_single_word_ancestry_by_uid_returns_404_when_no_ancestry(monkeypatch):
    monkeypatch.setattr("app.main.db_conn", FakeDbConn([]))

    response = TestClient(app).get("/api/ancestry/by-uid", params={"uid": "en::orphan#Noun"})

    assert response.status_code == 404
    assert response.json()["detail"] == "No documented ancestry found in the DV graph."


def test_get_ancestry_by_uid_queries_exact_uid_and_traverses_upward():
    tx = FakeTx([])

    assert get_ancestry_by_uid(tx, "en::brother#Noun") == []

    assert "MATCH (start:WordNode {uid: $uid})" in tx.last_query
    assert "VERTICAL_EDGE|LATERAL_EDGE|MORPHOLOGICAL_EDGE*1..20" in tx.last_query
    assert tx.last_params == {"uid": "en::brother#Noun"}
