"""Enhanced tweet tokenizer for English and Persian (Farsi).

This module provides a robust tokenizer tailored for social text (tweets).
Features:
- Unicode-aware tokenization with Persian support
- Normalization utilities (ZWNJ/ZWJ removal, Arabic/Persian letter mapping)
- Stable token extraction using `re.finditer` (no accidental tuple matches)
- Preserves emoticons and typical token types: URLs, mentions, hashtags,
  numbers, words with hyphens/apostrophes, emojis and punctuation tokens.

Public API:
- `normalize_text(text: str) -> str`
- `tokenize(text: str) -> list[str]`
- `preprocess(text: str, lowercase: bool = False, remove_punct: bool = False) -> list[str]`
"""

from __future__ import annotations

import re
import unicodedata
from typing import List

__all__ = ["normalize_text", "tokenize", "preprocess"]


# Unicode ranges / helpers for Persian (Farsi)
PERSIAN_ARABIC_RANGE = r"\u0600-\u06FF"  # Arabic + Persian letters block
ZWNJ = "\u200C"  # zero width non-joiner
ZWJ = "\u200D"   # zero width joiner


def _replace_arabic_persian_chars(s: str) -> str:
    """Map Arabic variants to Persian canonical forms where appropriate.

    Examples:
    - Arabic Yeh (\u064A) -> Farsi Yeh (\u06CC)
    - Arabic Kaf (\u0643) -> Persian Kaf (\u06A9)
    - Remove tatweel (Kashida, U+0640)
    """
    s = s.replace("\u064A", "\u06CC").replace("\u0643", "\u06A9").replace("\u0640", "")
    return s


def normalize_text(text: str) -> str:
    """Normalize input text for tokenization.

    - Ensure `text` is a string
    - Remove/control invisible characters (ZWNJ, ZWJ, ZERO WIDTH SPACE)
    - Normalize Unicode (NFC)
    - Map Arabic variants to Persian forms
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)

    # Normalize unicode
    txt = unicodedata.normalize("NFC", text)

    # Replace/strip unwanted zero-width characters with space to separate words
    txt = txt.replace(ZWNJ, " ").replace(ZWJ, " ").replace("\u200B", " ")

    # Map Arabic variants -> Persian
    txt = _replace_arabic_persian_chars(txt)

    return txt


# Emoticon patterns (simple) and emoji ranges (basic)
EMOTICON_RE_STR = r"(?:(?:[:=;][oO\-]?[)DdpP\/]|<3))"
# NOTE: explicit large Unicode escape sequences in source can trigger
# unicode-escape parsing issues. We'll avoid embedding \U escapes here
# and rely on simple ordinal checks in `preprocess` to detect emoji-like
# characters when needed.
EMOJI_RANGE = ""


# Token regex parts
_TOKEN_PARTS = [
    r"https?://\S+",                     # URLs
    r"www\.\S+",
    r"\b[\w.-]+@[\w.-]+\.[a-zA-Z]{2,}\b",  # emails
    EMOTICON_RE_STR,                        # emoticons like :) :D <3
    fr"(?:@[{PERSIAN_ARABIC_RANGE}\w_]+)",  # mentions (include Persian letters)
    fr"(?:\#(?:[{PERSIAN_ARABIC_RANGE}\w_]+(?:['\-_/\w]*[{PERSIAN_ARABIC_RANGE}\w_])?))",  # hashtags
    r"\b\d+[\d,\.]*\b",              # numbers (123, 1,234.56)
    fr"[{PERSIAN_ARABIC_RANGE}]+",        # Persian words
    r"[a-zA-Z][a-zA-Z'\-]+[a-zA-Z]",     # words with apostrophes/hyphens
    r"[\w_]+",                            # other word-like tokens (covers ascii words)
    r"[!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~]",  # punctuation
    r"\S",
]


# Build final token regex; to avoid inner capturing groups interfering with
# findall we use non-capturing groups and iterate over MatchObjects.
# Note: Python `re` does not support \p{P} by default; keep it but ignore
# if the engine doesn't support it — we'll rely on other parts.
TOKEN_PATTERN = r"(?:" + r"|".join(_TOKEN_PARTS) + r")"
TOKEN_RE = re.compile(TOKEN_PATTERN, re.VERBOSE | re.UNICODE | re.IGNORECASE)

# Emoticon compiled regex for preservation logic
_EMOTICON_RE = re.compile(EMOTICON_RE_STR, re.VERBOSE | re.IGNORECASE)


def tokenize(text: str) -> List[str]:
    """Tokenize text into a list of tokens.

    Uses `finditer` to return stable token strings (no tuple issues from groups).

    Examples
    --------
    >>> tokenize("I love #Python! @user 😊")
    ['I', 'love', '#Python', '!', '@user', '😊']
    """
    txt = normalize_text(text)
    if not txt:
        return []

    tokens: List[str] = [m.group(0) for m in TOKEN_RE.finditer(txt)]
    return tokens


def preprocess(text: str, lowercase: bool = False, remove_punct: bool = True) -> List[str]:
    """Tokenize and optionally normalize tokens.

    Parameters
    - lowercase: lowercases tokens except emoticons and emojis
    - remove_punct: drop tokens that are pure punctuation (default: True)
    """
    toks = tokenize(text)
    if not toks:
        return []

    out: List[str] = []
    for t in toks:
        # Optionally lowercase (but keep emoticons/emojis intact)
        # For emoji detection use ordinal threshold (simple heuristic).
        if lowercase and not (_EMOTICON_RE.fullmatch(t) or (len(t) > 0 and any(ord(ch) > 0x1F000 for ch in t))):
            t = t.lower()

        if remove_punct:
            if all(unicodedata.category(ch).startswith("P") for ch in t):
                continue

        out.append(t)

    return out

