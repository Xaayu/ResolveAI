import pytest

from App import retrieval


@pytest.fixture(autouse=True)
def deterministic_local_embeddings(monkeypatch):
    def embed(text: str, is_query: bool = False) -> tuple[float, ...]:
        normalized = text.lower()
        concepts = (
            ("refund", "money", "reimburse"),
            ("return",),
            ("delivery", "package", "delivered"),
            ("order",),
        )
        return tuple(
            float(any(term in normalized for term in terms))
            for terms in concepts
        )

    monkeypatch.setattr(retrieval, "_embed_text", embed)
