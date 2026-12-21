import time


def test_health_ready_and_meta(client):
    assert client.get("/health").json() == {"status": "ok"}
    ready = client.get("/health/ready")
    assert ready.status_code == 200 and ready.json()["checks"]["database"] == "ok"
    meta = client.get("/api/meta").json()
    assert "hybrid_rerank" in meta["retrieval_modes"] and meta["llm_configured"] is True


def test_cors_allows_the_configured_origin_only(client):
    ok = client.options("/api/documents", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    other = client.options("/api/documents", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in other.headers


def test_unexpected_errors_return_generic_500_without_internals(client, monkeypatch):
    from app.services import query_service

    def boom(*args, **kwargs):
        raise RuntimeError("secret internal detail /etc/passwd")

    monkeypatch.setattr(query_service, "ask", boom)
    res = client.post("/api/query", json={"question": "x"})
    assert res.status_code == 500
    assert res.json()["error"]["code"] == "internal_error"
    assert "secret" not in res.text


def test_dataset_info(client):
    info = client.get("/api/evaluation/dataset").json()
    assert info["n_questions"] == 28 and info["n_answerable"] == 23 and info["problems"] == []


def test_dataset_missing_returns_404(make_client, tmp_path):
    client = make_client(EVAL_DATASET_DIR=str(tmp_path / "nowhere"))
    assert client.get("/api/evaluation/dataset").status_code == 404
    assert client.post("/api/evaluation/runs", json={}).status_code == 404


def test_bm25_evaluation_run_completes_and_is_stored(client):
    started = client.post("/api/evaluation/runs", json={"modes": ["bm25"], "chunk_sizes": [500, 800]})
    assert started.status_code == 202
    run_id = started.json()["id"]
    run = client.get(f"/api/evaluation/runs/{run_id}").json()
    for _ in range(20):  # the background task normally finishes before the test client returns
        if run["status"] != "running":
            break
        time.sleep(0.2)
        run = client.get(f"/api/evaluation/runs/{run_id}").json()
    assert run["status"] == "completed", run
    assert [s["chunk_size"] for s in run["results"]["summary"]] == [500, 800]
    assert run["results"]["summary"][0]["n_questions"] == 23
    assert any(r["id"] == run_id for r in client.get("/api/evaluation/runs").json())


def test_invalid_evaluation_request_is_rejected(client):
    assert client.post("/api/evaluation/runs", json={"modes": ["magic"]}).status_code == 422
    assert client.get("/api/evaluation/runs/unknown").status_code == 404
