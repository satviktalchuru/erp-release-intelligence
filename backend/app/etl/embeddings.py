"""Embedding generation for semantic search.

Uses OpenAI text-embedding-3-small (dimensions=384) when a key is set;
otherwise a deterministic token feature-hashing embedder so local demos
work without any external service. Both produce unit-normalized vectors
of the same dimension, stored in pgvector.
"""
import hashlib
import math
import re

from app.config import settings

TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def embed_text(text: str) -> tuple[list[float], str]:
    if settings.openai_api_key:
        try:
            return _openai_embed(text), "openai"
        except Exception:
            pass
    return _hash_embed(text), "hash"


def _openai_embed(text: str) -> list[float]:
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.embeddings.create(
        model=settings.embedding_model,
        input=text[:8000],
        dimensions=settings.embedding_dim,
    )
    return response.data[0].embedding


def _hash_embed(text: str) -> list[float]:
    dim = settings.embedding_dim
    vector = [0.0] * dim
    tokens = TOKEN_RE.findall(text.lower())
    for i, token in enumerate(tokens):
        # unigram + bigram features
        for feature in (token, tokens[i - 1] + "_" + token if i else token):
            digest = hashlib.md5(feature.encode()).digest()
            index = int.from_bytes(digest[:4], "little") % dim
            sign = 1.0 if digest[4] % 2 else -1.0
            vector[index] += sign
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / norm for v in vector]
