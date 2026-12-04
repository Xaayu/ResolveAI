import json
import logging
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastembed import TextEmbedding
from pydantic import ValidationError

from App.policy_schemas import PolicyRecord

logger = logging.getLogger(__name__)

POLICY_FILE = (
    Path(__file__).resolve().parent.parent
    / "Data"
    / "policies.json"
)
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
MIN_RELEVANCE_SCORE = 0.65
CONFLICT_SCORE_MARGIN = 0.04
CHUNK_SIZE_WORDS = 120
CHUNK_OVERLAP_WORDS = 20


@lru_cache(maxsize=1)
def _embedding_model() -> TextEmbedding:
    return TextEmbedding(model_name=EMBEDDING_MODEL)


@lru_cache(maxsize=512)
def _embed_text(text: str, is_query: bool = False) -> tuple[float, ...]:
    model = _embedding_model()
    if is_query:
        embedding = next(model.query_embed(text))
    else:
        embedding = next(model.embed([text]))
    return tuple(float(value) for value in embedding)


def _cosine_similarity(
    left: tuple[float, ...],
    right: tuple[float, ...],
) -> float:
    dot_product = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))

    if not left_norm or not right_norm:
        return 0.0

    return dot_product / (left_norm * right_norm)


def _chunk_policy(policy: dict[str, Any]) -> list[dict[str, Any]]:
    words = policy["content"].split()
    if len(words) <= CHUNK_SIZE_WORDS:
        return [policy]

    step = CHUNK_SIZE_WORDS - CHUNK_OVERLAP_WORDS
    chunks = []
    for start in range(0, len(words), step):
        content = " ".join(words[start:start + CHUNK_SIZE_WORDS])
        chunk = {**policy, "content": content}
        chunks.append(chunk)
        if start + CHUNK_SIZE_WORDS >= len(words):
            break

    return chunks


def _load_policies() -> tuple[list[dict[str, Any]] | None, str | None]:
    try:
        with POLICY_FILE.open("r", encoding="utf-8") as file:
            raw_policies = json.load(file)
    except (OSError, json.JSONDecodeError):
        return None, "policy_data_unavailable"

    if not isinstance(raw_policies, list):
        return None, "policy_data_unavailable"

    policies = []
    for raw_policy in raw_policies:
        try:
            policy = PolicyRecord.model_validate(raw_policy)
        except (ValidationError, TypeError):
            return None, "policy_data_unavailable"
        policies.extend(_chunk_policy(policy.model_dump()))

    return policies, None


def retrieve_policies(
    topic: str | None = None,
    *,
    query: str | None = None,
    top_k: int = 3,
) -> dict[str, Any]:
    """Retrieve relevant approved policy chunks using local embeddings."""
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    if query is None:
        if topic is None:
            raise ValueError("A query or topic is required")
        query = topic.replace("_", " ")
    if not query.strip():
        return {
            "success": True,
            "policies": [],
        }

    policies, error = _load_policies()
    if error:
        return {
            "success": False,
            "error": error,
            "policies": [],
        }

    assert policies is not None
    candidates = [
        policy
        for policy in policies
        if topic is None or policy["topic"] == topic
    ]
    if not candidates:
        return {
            "success": True,
            "policies": [],
        }

    try:
        query_embedding = _embed_text(query, is_query=True)
        policy_scores: dict[str, tuple[float, dict[str, Any]]] = {}
        for policy in candidates:
            document = (
                f"Topic: {policy['topic']}. Title: {policy['title']}. "
                f"{policy['content']}"
            )
            score = _cosine_similarity(
                query_embedding,
                _embed_text(document),
            )
            policy_id = policy["policy_id"]
            previous = policy_scores.get(policy_id)
            if previous is None or score > previous[0]:
                policy_scores[policy_id] = (score, policy)
    except Exception:
        logger.exception("Local policy embedding retrieval failed")
        return {
            "success": False,
            "error": "embedding_model_unavailable",
            "policies": [],
        }

    ranked = sorted(
        policy_scores.values(),
        key=lambda item: item[0],
        reverse=True,
    )
    relevant = [
        item
        for item in ranked
        if item[0] >= MIN_RELEVANCE_SCORE
    ]

    if (
        topic is None
        and len(relevant) > 1
        and relevant[0][1]["topic"] != relevant[1][1]["topic"]
        and relevant[0][0] - relevant[1][0] <= CONFLICT_SCORE_MARGIN
    ):
        return {
            "success": False,
            "error": "conflicting_evidence",
            "policies": [],
        }

    return {
        "success": True,
        "policies": [
            policy
            for _, policy in relevant[:top_k]
        ],
    }
