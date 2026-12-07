import time
from uuid import uuid4

import pytest
import jwt
from fastapi.testclient import TestClient

from App import retrieval
from App.api import app


@pytest.fixture(autouse=True)
def deterministic_local_embeddings(monkeypatch):
    def embed(text: str, is_query: bool = False) -> tuple[float, ...]:
        _ = is_query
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


@pytest.fixture(autouse=True)
def isolate_api_configuration(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "AUTH_JWT_SECRET",
        "test-only-signing-secret-with-at-least-32-bytes",
    )
    monkeypatch.setenv("AUTH_JWT_ISSUER", "resolveai-tests")
    monkeypatch.setenv("AUTH_JWT_AUDIENCE", "resolveai-api-tests")
    monkeypatch.setenv(
        "RESOLVEAI_STATE_DB",
        str(tmp_path / "resolveai-state.sqlite3"),
    )


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers():
    def create_headers(
        customer_id: str = "C101",
        idempotency_key: str | None = None,
        *,
        expires_in: int = 3600,
        audience: str = "resolveai-api-tests",
        issuer: str = "resolveai-tests",
        secret: str = "test-only-signing-secret-with-at-least-32-bytes",
        roles: list[str] | None = None,
    ) -> dict[str, str]:
        claims = {
            "sub": customer_id,
            "iss": issuer,
            "aud": audience,
            "exp": int(time.time()) + expires_in,
        }
        if roles is not None:
            claims["roles"] = roles
        token = jwt.encode(
            claims,
            secret,
            algorithm="HS256",
        )
        return {
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": idempotency_key or str(uuid4()),
        }

    return create_headers


@pytest.fixture
def reviewer_headers(auth_headers):
    return auth_headers(customer_id="agent-007", roles=["support_agent"])
