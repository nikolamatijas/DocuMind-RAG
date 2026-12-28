import json
from pathlib import Path

import pytest

from documind.rag.chunking.adapters.huggingface.token_counter import TokenCounter


@pytest.fixture
def tokenizer_path(tmp_path: Path) -> str:
    """Return a file in the usual format, where every word is a token.

    Like a real one, it adds a start and an end. It also cuts texts after 4 tokens and
    fills up the shorter ones.
    """
    words = ["[UNK]", "<s>", "</s>", "books", "are", "returned", "within", "days"]
    start, end = ({"SpecialToken": {"id": token, "type_id": 0}} for token in ("<s>", "</s>"))
    first, second = ({"Sequence": {"id": name, "type_id": 0}} for name in ("A", "B"))
    tokenizer = {
        "version": "1.0",
        "truncation": {
            "direction": "Right",
            "max_length": 4,
            "strategy": "LongestFirst",
            "stride": 0,
        },
        "padding": {
            "strategy": {"Fixed": 4},
            "direction": "Right",
            "pad_to_multiple_of": None,
            "pad_id": 0,
            "pad_type_id": 0,
            "pad_token": "[UNK]",
        },
        "added_tokens": [],
        "normalizer": None,
        "pre_tokenizer": {"type": "Whitespace"},
        "post_processor": {
            "type": "TemplateProcessing",
            "single": [start, first, end],
            "pair": [start, first, end, second, end],
            "special_tokens": {
                token: {"id": token, "ids": [words.index(token)], "tokens": [token]}
                for token in ("<s>", "</s>")
            },
        },
        "decoder": None,
        "model": {
            "type": "WordLevel",
            "vocab": {word: number for number, word in enumerate(words)},
            "unk_token": "[UNK]",
        },
    }
    path = tmp_path / "tokenizer.json"
    path.write_text(json.dumps(tokenizer), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize(
    ("text", "tokens"),
    [("", 0), ("books", 1), ("books are returned within days", 5)],
    ids=["empty", "shorter than the filled length", "longer than the cut length"],
)
def test_only_the_tokens_of_the_text_are_counted(
    tokenizer_path: str, text: str, tokens: int
) -> None:
    assert TokenCounter(tokenizer_path).count(text) == tokens
