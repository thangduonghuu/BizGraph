from bizgraph.ingestion.base import RawSection, chunk_sections, estimate_tokens


def test_chunk_sections_preserves_location_and_order():
    sections = [
        RawSection(text="First paragraph.\n\nSecond paragraph.", location={"page": 1}),
        RawSection(text="Third paragraph.", location={"page": 2}),
    ]
    chunks = chunk_sections(sections, doc_id="d1", doc_type="pdf", source_file="f.pdf")
    assert [c.location for c in chunks] == [{"page": 1}, {"page": 2}]
    assert [c.order for c in chunks] == [0, 1]
    assert chunks[0].chunk_id == "d1_c0000"
    assert "First paragraph." in chunks[0].text
    assert "Second paragraph." in chunks[0].text


def test_chunk_sections_splits_oversized_section():
    long_text = "Sentence number {}. ".format  # noqa: UP032
    text = "\n\n".join(long_text(i) * 20 for i in range(10))
    sections = [RawSection(text=text, location={"page": 1})]
    chunks = chunk_sections(
        sections,
        doc_id="d2",
        doc_type="pdf",
        source_file="f.pdf",
        target_tokens=50,
        overlap_tokens=5,
    )
    assert len(chunks) > 1
    assert all(c.token_count <= 65 for c in chunks)  # allows overlap slack


def test_estimate_tokens_nonzero_for_short_text():
    assert estimate_tokens("hi") >= 1
