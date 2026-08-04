from bizgraph.ingestion.manifest import DocRecord


def test_doc_record_stale_when_never_processed():
    rec = DocRecord(doc_id="d1", filename="f.txt", doc_type="txt", content_hash="sha256:abc")
    assert rec.is_stale


def test_doc_record_not_stale_when_hash_matches():
    rec = DocRecord(
        doc_id="d1",
        filename="f.txt",
        doc_type="txt",
        content_hash="sha256:abc",
        last_processed_hash="sha256:abc",
        status="extracted",
    )
    assert not rec.is_stale


def test_doc_record_stale_when_hash_changed():
    rec = DocRecord(
        doc_id="d1",
        filename="f.txt",
        doc_type="txt",
        content_hash="sha256:new",
        last_processed_hash="sha256:old",
        status="extracted",
    )
    assert rec.is_stale


def test_doc_record_stale_when_status_error_even_if_hash_matches():
    rec = DocRecord(
        doc_id="d1",
        filename="f.txt",
        doc_type="txt",
        content_hash="sha256:abc",
        last_processed_hash="sha256:abc",
        status="error",
    )
    assert rec.is_stale
