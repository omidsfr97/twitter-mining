"""
Sentiment analysis module (PMI-based semantic orientation).

Provides functions to compute document frequencies, PMI and semantic
orientation. Also includes lexicon loading helper.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
from collections import Counter
from pathlib import Path
from typing import Iterable, List, Dict, Tuple

from .cooccurrence import get_stopwords, load_tokens


def default_seed_lexicons() -> Tuple[List[str], List[str]]:
    pos = ['good', 'great', 'positive', 'safe', 'effective', 'helpful']
    neg = ['bad', 'worse', 'negative', 'unsafe', 'ineffective', 'harmful']
    return pos, neg


def compute_document_frequencies(token_lists: Iterable[List[str]], stopwords_lang: str = 'english') -> Tuple[Counter, int]:
    sw = get_stopwords(stopwords_lang)
    df = Counter()
    total = 0
    for toks in token_lists:
        total += 1
        lower_tokens = [t if t.startswith(':') or t == '<3' else t.lower() for t in toks]
        terms_only = set([t for t in lower_tokens if t and not t.startswith(('#', '@')) and t not in sw])
        df.update(terms_only)
    return df, total


def pmi(count_xy: int, count_x: int, count_y: int, total_docs: int, eps=1e-9) -> float:
    p_xy = (count_xy + eps) / total_docs
    p_x = (count_x + eps) / total_docs
    p_y = (count_y + eps) / total_docs
    return math.log2(p_xy / (p_x * p_y))


def semantic_orientation(df: Counter, pair_counter: Counter, total_docs: int, pos_seeds: List[str], neg_seeds: List[str]) -> Dict[str, float]:
    so = {}
    for term, count in df.items():
        pos_score = 0.0
        neg_score = 0.0
        for p in pos_seeds:
            c = pair_counter.get((min(term, p), max(term, p)), 0) if term != p else count
            pos_score += pmi(c, count, df.get(p, 0), total_docs)
        for n in neg_seeds:
            c = pair_counter.get((min(term, n), max(term, n)), 0) if term != n else count
            neg_score += pmi(c, count, df.get(n, 0), total_docs)
        so[term] = pos_score - neg_score
    return so


def load_lexicon_file(path: str) -> List[str]:
    p = Path(path)
    if not p.exists():
        return []
    import string

    res = []
    for line in p.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith(';'):
            continue
        token = line.lower().strip()
        token = token.strip(string.punctuation + '“”‘’')
        if token:
            res.append(token)
    return res


def load_lexicons(dir_path: str) -> Tuple[List[str], List[str]]:
    p = Path(dir_path)
    pos = load_lexicon_file(str(p / 'positive-words.txt'))
    neg = load_lexicon_file(str(p / 'negative-words.txt'))
    if not pos or not neg:
        return default_seed_lexicons()
    return pos, neg


__all__ = ['compute_document_frequencies', 'semantic_orientation', 'pmi', 'load_lexicons', 'default_seed_lexicons']
