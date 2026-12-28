"""Counts tokens with the tokenizer file that is published with the embedding model."""

from tokenizers import Tokenizer


class TokenCounter:
    def __init__(self, tokenizer_path: str) -> None:
        self._tokenizer = Tokenizer.from_file(tokenizer_path).compile()

    def count(self, text: str) -> int:
        """Return the tokens of the text alone, without the ones that mark its start and end.

        The file can say that long texts are cut or short ones filled up. Both would give a
        wrong number, so both are turned off.
        """
        encoding = self._tokenizer.encode(
            text, add_special_tokens=False, truncation=None, padding=None
        )
        return len(encoding)
