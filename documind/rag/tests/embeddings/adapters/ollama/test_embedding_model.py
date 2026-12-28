"""Ollama itself is not called: its answers are prepared here."""

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from documind.rag.embeddings.adapters.ollama.embedding_model import OllamaEmbeddingModel
from documind.rag.embeddings.errors import EmbeddingError, TextsRejectedError

TEXTS = ["Books are returned within 21 days.", "Guests may borrow them too."]
ANSWER = {
    "embeddings": [[0.6, 0.8], [1.0, 0.0]],
    "prompt_eval_count": 14,
    "total_duration": 2_000_000_000,
}


def make_model(respond: Callable[[httpx.Request], httpx.Response]) -> OllamaEmbeddingModel:
    transport = httpx.MockTransport(respond)
    return OllamaEmbeddingModel("http://ollama.invalid", "example-model", transport=transport)


def test_vectors_come_from_the_answer() -> None:
    model = make_model(lambda request: httpx.Response(200, json=ANSWER))

    assert model.embed_chunks(TEXTS) == [[0.6, 0.8], [1.0, 0.0]]


def test_long_texts_must_not_be_cut_silently() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=ANSWER)

    make_model(respond).embed_chunks(TEXTS)

    assert requests[0].url == "http://ollama.invalid/api/embed"
    assert json.loads(requests[0].content) == {
        "model": "example-model",
        "input": TEXTS,
        "truncate": False,
    }


@pytest.mark.parametrize("status_code", [400, 413, 500])
def test_answer_that_blames_the_texts_is_a_rejection(status_code: int) -> None:
    model = make_model(lambda request: httpx.Response(status_code))

    with pytest.raises(TextsRejectedError, match=f"HTTP {status_code}"):
        model.embed_chunks(TEXTS)


@pytest.mark.parametrize("status_code", [404, 503])
def test_other_error_answers_do_not_blame_the_texts(status_code: int) -> None:
    model = make_model(lambda request: httpx.Response(status_code))

    with pytest.raises(EmbeddingError, match=f"HTTP {status_code}") as caught:
        model.embed_chunks(TEXTS)

    assert not isinstance(caught.value, TextsRejectedError)


@pytest.mark.parametrize("failure", [httpx.ConnectError, httpx.ReadTimeout])
def test_service_that_does_not_answer_does_not_blame_the_texts(
    failure: type[httpx.RequestError],
) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        raise failure("no answer")

    with pytest.raises(EmbeddingError, match=failure.__name__) as caught:
        make_model(respond).embed_chunks(TEXTS)

    assert not isinstance(caught.value, TextsRejectedError)


def test_missing_vector_is_an_error() -> None:
    answer = ANSWER | {"embeddings": [[0.6, 0.8]]}
    model = make_model(lambda request: httpx.Response(200, json=answer))

    with pytest.raises(EmbeddingError, match="1 vectors for 2 texts"):
        model.embed_chunks(TEXTS)


def test_texts_are_not_logged(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The project's logger does not pass messages on, and caplog listens at the root.
    monkeypatch.setattr(logging.getLogger("documind"), "propagate", True)
    model = make_model(lambda request: httpx.Response(200, json=ANSWER))

    with caplog.at_level(logging.INFO):
        model.embed_chunks(TEXTS)

    assert "texts=2 tokens=14 seconds=2.0" in caplog.text
    assert not any(text in caplog.text for text in TEXTS)
