from tests.conftest import make_pdf, upload


def test_upload_list_get_delete_roundtrip(client, corpus_pdf_bytes):
    res = upload(client, "notes.pdf", corpus_pdf_bytes)
    assert res.status_code == 200
    result = res.json()["results"][0]
    assert result["status"] == "ready"
    doc = result["document"]
    assert doc["filename"] == "notes.pdf" and doc["page_count"] == 6 and doc["chunk_count"] > 0

    assert [d["id"] for d in client.get("/api/documents").json()] == [doc["id"]]
    assert client.get(f"/api/documents/{doc['id']}").json()["status"] == "ready"

    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert client.get("/api/documents").json() == []
    missing = client.get(f"/api/documents/{doc['id']}")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "not_found"


def test_duplicate_upload_is_detected(client, corpus_pdf_bytes):
    upload(client, "a.pdf", corpus_pdf_bytes)
    again = upload(client, "renamed.pdf", corpus_pdf_bytes).json()["results"][0]
    assert again["status"] == "duplicate"
    assert len(client.get("/api/documents").json()) == 1


def test_multiple_pdfs_in_one_request(client):
    files = [("files", ("one.pdf", make_pdf("alpha document"), "application/pdf")),
             ("files", ("two.pdf", make_pdf("beta document"), "application/pdf"))]
    results = client.post("/api/documents", files=files).json()["results"]
    assert [r["status"] for r in results] == ["ready", "ready"]
    assert len(client.get("/api/documents").json()) == 2


def test_non_pdf_extension_is_rejected_per_file(client):
    result = upload(client, "notes.txt", b"hello", "text/plain").json()["results"][0]
    assert result["status"] == "failed" and result["error_code"] == "unsupported_file_type"
    assert client.get("/api/documents").json() == []


def test_fake_pdf_without_header_is_rejected(client):
    result = upload(client, "fake.pdf", b"this is not a pdf").json()["results"][0]
    assert result["status"] == "failed" and result["error_code"] == "unsupported_file_type"


def test_oversized_file_is_rejected(client):
    big = b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10)
    result = upload(client, "big.pdf", big).json()["results"][0]
    assert result["status"] == "failed" and result["error_code"] == "file_too_large"


def test_corrupt_pdf_is_recorded_as_failed_and_excluded_from_search(client):
    result = upload(client, "broken.pdf", b"%PDF-1.4\nthis body is broken").json()["results"][0]
    assert result["status"] == "failed" and result["document"]["status"] == "failed"
    assert result["document"]["error_message"]
    ask = client.post("/api/query", json={"question": "anything"})
    assert ask.status_code == 409 and ask.json()["error"]["code"] == "no_documents"


def test_too_many_files_is_a_bad_request(client):
    files = [("files", (f"{i}.pdf", make_pdf(f"doc {i}"), "application/pdf")) for i in range(4)]
    res = client.post("/api/documents", files=files)
    assert res.status_code == 400 and res.json()["error"]["code"] == "bad_request"


def test_delete_unknown_document(client):
    assert client.delete("/api/documents/does-not-exist").status_code == 404
