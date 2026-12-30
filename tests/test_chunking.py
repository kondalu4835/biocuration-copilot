from scripts.build_index import chunk_text, count_tokens


def test_chunks_stay_under_size_and_overlap():
    paragraphs = [" ".join(f"p{p}w{i}" for i in range(180)) for p in range(5)]
    long_one = " ".join(f"long{i}" for i in range(1200))
    chunks = chunk_text("\n\n".join(paragraphs + [long_one]), size=500, overlap=80)
    assert len(chunks) > 2
    assert all(count_tokens(c) <= 500 for c in chunks)
    # the end of one chunk shows up again at the start of the next
    assert chunks[0].split()[-1] in chunks[1]
    assert "long1199" in chunks[-1]
