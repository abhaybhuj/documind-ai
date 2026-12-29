import hashlib
import re
from abc import ABC, abstractmethod
from typing import List

import httpx
import numpy as np


_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


class EmbeddingProvider(ABC):
    """Replaceable interface for text embedding providers."""

    @property
    @abstractmethod
    def dimension(self) -> int:
        ...

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Return an L2-normalized float32 matrix of shape (N, dim)."""
        ...

    def embed_query(self, query: str) -> np.ndarray:
        vecs = self.embed_texts([query])
        return vecs[0]


class LocalHashNgramEmbeddingProvider(EmbeddingProvider):
    """
    Deterministic, zero-download multilingual embedding provider using
    signed feature hashing over word unigrams, word bigrams, and character 3-5 grams.
    Produces L2-normalized dense float32 vectors suitable for FAISS IndexFlatIP.
    """

    def __init__(self, dim: int = 384) -> None:
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self._dim), dtype=np.float32)

        matrix = np.zeros((len(texts), self._dim), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            vec = matrix[row_idx]
            tokens = _TOKEN_RE.findall((text or "").lower())
            if not tokens:
                continue

            for tok in tokens:
                self._add_feature(vec, f"w:{tok}", 2.0)

            for i in range(len(tokens) - 1):
                self._add_feature(vec, f"b:{tokens[i]}_{tokens[i + 1]}", 1.5)

            for tok in tokens:
                padded = f"^{tok}$"
                for n in (3, 4):
                    if len(padded) >= n:
                        for j in range(len(padded) - n + 1):
                            self._add_feature(vec, f"c{n}:{padded[j:j+n]}", 0.6)

            norm = float(np.linalg.norm(vec))
            if norm > 0.0:
                vec /= norm

        return matrix

    def _add_feature(self, vec: np.ndarray, feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little", signed=False)
        idx = val % self._dim
        sign = 1.0 if ((val >> 63) & 1) == 0 else -1.0
        vec[idx] += sign * weight


class OpenAICompatibleEmbeddingProvider(EmbeddingProvider):
    """Provider for OpenAI-compatible /embeddings endpoints."""

    def __init__(self, base_url: str, api_key: str, model: str, dim: int = 1536, timeout: int = 30) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._dim = dim
        self._timeout = timeout

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self._dim), dtype=np.float32)

        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(
                f"{self._base_url}/embeddings",
                headers=headers,
                json={"model": self._model, "input": texts},
            )
            resp.raise_for_status()
            data = resp.json()["data"]

        vecs = np.array([item["embedding"] for item in sorted(data, key=lambda x: x["index"])], dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vecs / norms


def build_embedding_provider(provider_name: str, dim: int, base_url: str = "", api_key: str = "", model: str = "") -> EmbeddingProvider:
    if provider_name == "openai_compatible" and base_url:
        return OpenAICompatibleEmbeddingProvider(base_url=base_url, api_key=api_key, model=model, dim=dim)
    return LocalHashNgramEmbeddingProvider(dim=dim)
