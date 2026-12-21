from app.rag import Retriever, ask


def test_retrieval_with_citations():
    r = Retriever([
        {"source": "returns.md", "text": "Returns are accepted within 30 days for a full refund."},
        {"source": "shipping.md", "text": "Express delivery takes 1 to 2 business days."},
    ])
    out = ask("What is the return window for a refund?", r)
    assert "30 days" in out["answer"]
    assert out["citations"][0]["source"] == "returns.md"
    assert out["mode"] == "extractive"  # no API key in tests


def test_no_match():
    out = ask("quantum chromodynamics lattice", Retriever([]))
    assert out["citations"] == []
