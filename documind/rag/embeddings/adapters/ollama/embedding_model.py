"""Vectors from a model that runs in Ollama, which is a separate service."""

import logging

import httpx

from documind.rag.embeddings.errors import EmbeddingError, TextsRejectedError
from documind.rag.embeddings.interfaces import Vector

logger = logging.getLogger(__name__)

# In seconds. The first request also loads the model, and without a GPU a batch is slow.
_TIMEOUT = httpx.Timeout(10, read=120)
# Only for a connection that cannot be made. A text that failed would fail again.
_CONNECTION_RETRIES = 2

# A text that is too long gives 400 or 413. One that the model cannot calculate gives 400 or 500.
_REJECTED_STATUS_CODES = {400, 413, 500}


class OllamaEmbeddingModel:
    """Implements EmbeddingModel."""

    def __init__(
        self, base_url: str, model_name: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._model_name = model_name
        self._client = httpx.Client(
            base_url=base_url,
            timeout=_TIMEOUT,
            transport=transport or httpx.HTTPTransport(retries=_CONNECTION_RETRIES),
        )

    def embed_chunks(self, texts: list[str]) -> list[Vector]:
        # Without "truncate" Ollama would cut a text that is too long and report nothing.
        request = {"model": self._model_name, "input": texts, "truncate": False}
        try:
            response = self._client.post("/api/embed", json=request)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            status_code = error.response.status_code
            error_type = (
                TextsRejectedError if status_code in _REJECTED_STATUS_CODES else EmbeddingError
            )
            raise error_type(f"Ollama answered with HTTP {status_code}.") from error
        except httpx.HTTPError as error:
            raise EmbeddingError(f"Ollama cannot be reached: {type(error).__name__}.") from error

        answer = response.json()
        vectors = answer["embeddings"]
        if len(vectors) != len(texts):
            raise EmbeddingError(f"Ollama returned {len(vectors)} vectors for {len(texts)} texts.")
        logger.info(
            "Ollama model=%s texts=%d tokens=%d seconds=%.1f",
            self._model_name,
            len(texts),
            answer["prompt_eval_count"],
            answer["total_duration"] / 1e9,  # Ollama gives nanoseconds.
        )
        return vectors
