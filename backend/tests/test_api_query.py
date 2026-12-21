from tests.conftest import make_pdf, upload


def test_question_without_documents_returns_409(client):
    res = client.post("/api/query", json={"question": "What is RAG?"})
    assert res.status_code == 409 and res.json()["error"]["code"] == "no_documents"


def test_answer_has_citations_and_retrieved_passages(client, corpus_pdf_bytes):
    upload(client, "notes.pdf", corpus_pdf_bytes)
    res = client.post("/api/query", json={"question": "What constant is usually used in reciprocal rank fusion?",
                                          "mode": "hybrid", "session_id": "s1"})
    assert res.status_code == 200
    body = res.json()
    assert body["answer"] and body["mode"] == "hybrid" and body["latency_ms"] >= 0
    assert body["retrieved"] and body["retrieved"][0]["rank"] == 1
    assert body["citations"] and body["citations"][0]["source"] == "notes.pdf"
    cited = {c["n"] for c in body["citations"]}
    assert {r["rank"] for r in body["retrieved"] if r["cited"]} == cited

    history = client.get("/api/query/history", params={"session_id": "s1"}).json()
    assert len(history) == 1 and history[0]["question"].startswith("What constant")


def test_search_can_be_scoped_to_one_document(client):
    a = upload(client, "a.pdf", make_pdf("Zebras are striped animals")).json()["results"][0]["document"]["id"]
    b = upload(client, "b.pdf", make_pdf("Tractors are farm vehicles")).json()["results"][0]["document"]["id"]
    res = client.post("/api/query", json={"question": "animals and vehicles", "document_ids": [b], "mode": "bm25"})
    assert res.status_code == 200
    assert {r["document_id"] for r in res.json()["retrieved"]} == {b}
    assert a not in {r["document_id"] for r in res.json()["retrieved"]}


def test_unknown_document_id_returns_404(client, corpus_pdf_bytes):
    upload(client, "notes.pdf", corpus_pdf_bytes)
    res = client.post("/api/query", json={"question": "hello", "document_ids": ["nope"]})
    assert res.status_code == 404


def test_validation_errors_use_the_error_envelope(client):
    empty = client.post("/api/query", json={"question": ""})
    assert empty.status_code == 422 and empty.json()["error"]["code"] == "validation_error"
    bad_mode = client.post("/api/query", json={"question": "x", "mode": "magic"})
    assert bad_mode.status_code == 422
    assert client.post("/api/query", json={"question": "x", "top_k": 99}).status_code == 422


def test_missing_gemini_key_returns_503_not_500(make_client, corpus_pdf_bytes):
    client = make_client(LLM_BACKEND="gemini", GEMINI_API_KEY="")
    upload(client, "notes.pdf", corpus_pdf_bytes)
    res = client.post("/api/query", json={"question": "What is RAG?"})
    assert res.status_code == 503 and res.json()["error"]["code"] == "service_unavailable"
    assert "GEMINI_API_KEY" in res.json()["error"]["message"]
