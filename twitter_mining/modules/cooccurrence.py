"""
Co-occurrence analysis module (self-contained).

Provides functions to build co-occurrence matrices and export graphs/edgelists.
"""
from __future__ import annotations

import argparse
import json
import logging
import string
from collections import defaultdict, Counter
from itertools import combinations
from pathlib import Path
from typing import Iterable, List, Set, Tuple, Dict, Any
import csv

try:
    import nltk
    from nltk.corpus import stopwords
except Exception:
    nltk = None
    stopwords = None

try:
    import networkx as nx
except Exception:
    nx = None


def load_tokens(path: str) -> Iterable[List[str]]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    with p.open('r', encoding='utf-8') as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                logging.warning("Skipping malformed JSON line %s", lineno)
                continue
            toks = obj.get('tokens')
            if not isinstance(toks, list):
                logging.warning("Skipping line %s: missing or invalid 'tokens' field", lineno)
                continue
            yield toks


def get_stopwords(lang: str = 'english') -> Set[str]:
    """Get stopwords for a given language. Supports 'english', 'fa'/'farsi'/'persian'."""
    lang = lang.lower()
    lang_map = {'en': 'english', 'english': 'english', 'fa': 'farsi', 'farsi': 'farsi', 'persian': 'farsi'}
    lang_key = lang_map.get(lang, lang)

    extra = set(['rt', 'via', '…', '«', '»'])
    punctuation = set(string.punctuation)

    # Persian-specific handling
    if lang_key == 'farsi':
        from pathlib import Path
        persian_file = Path(__file__).parent.parent / 'lexicons' / 'persian-stopwords.txt'
        persian_stops = set()
        if persian_file.exists():
            try:
                with persian_file.open('r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith(';'):
                            persian_stops.add(line)
            except Exception as e:
                logging.warning(f"Could not load Persian stopwords: {e}")
        if persian_stops:
            return persian_stops.union(extra).union(punctuation)
        # Fallback
        fallback = {
            'و', 'در', 'به', 'از', 'برای', 'با', 'یک', 'این', 'آن', 'است',
            'اینجا', 'آنجا', 'کردم', 'کند', 'شد', 'شده', 'نیست', 'نمی',
            'من', 'تو', 'او', 'ما', 'شما', 'آنها'
        }
        return fallback.union(extra).union(punctuation)

    # English and other languages
    if stopwords is not None:
        try:
            words = set(stopwords.words(lang_key))
            return words.union(extra).union(punctuation)
        except LookupError:
            try:
                if nltk is not None:
                    nltk.download('stopwords', quiet=True)
                    words = set(stopwords.words(lang_key))
                    return words.union(extra).union(punctuation)
            except Exception:
                logging.warning("Could not download NLTK stopwords; falling back to small set")

    fallback = {
        'a', 'an', 'the', 'and', 'or', 'if', 'in', 'on', 'for', 'to', 'is', 'it', 'of',
        'that', 'this', 'be', 'are', 'was', 'were', 'as', 'by', 'with', 'have', 'has', 'had', 'not'
    }
    return fallback.union(extra).union(punctuation)


def build_cooccurrence_matrix(token_lists: Iterable[List[str]], stopword_lang: str = 'english'):
    sw = get_stopwords(stopword_lang)

    com = defaultdict(lambda: defaultdict(int))
    pair_counter = Counter()
    total_tweets = 0

    for toks in token_lists:
        total_tweets += 1
        lower_tokens = [t if t.startswith(':') or t == '<3' else t.lower() for t in toks]
        terms_only = [t for t in lower_tokens if t and not t.startswith(('#', '@')) and t not in sw]
        unique_terms = sorted(set(terms_only))
        for a, b in combinations(unique_terms, 2):
            com[a][b] += 1
            pair_counter[(a, b)] += 1

    return com, pair_counter, total_tweets


def extract_top_pairs(pair_counter: Counter, top_n: int = 20):
    return pair_counter.most_common(top_n)


def search_term_cooccurrence(token_lists: Iterable[List[str]], search_term: str, stopword_lang: str = 'english', top_n: int = 20):
    sw = get_stopwords(stopword_lang)
    search = search_term.lower()
    counter = Counter()
    for toks in token_lists:
        lower_tokens = [t if t.startswith(':') or t == '<3' else t.lower() for t in toks]
        terms_only = [t for t in lower_tokens if t and not t.startswith(('#', '@')) and t not in sw]
        if search in terms_only:
            for t in terms_only:
                if t != search:
                    counter[t] += 1
    return counter


def export_edgelist(pair_counter, out_path: str):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['source', 'target', 'weight'])
        for (a, b), wgt in pair_counter.items():
            w.writerow([a, b, wgt])


def build_graph_and_export(pair_counter, out_graphml: str = None, out_edgelist: str = None):
    if out_edgelist:
        export_edgelist(pair_counter, out_edgelist)
    if out_graphml:
        if nx is None:
            raise RuntimeError('networkx not installed; cannot export graphml')
        G = nx.Graph()
        for (a, b), wgt in pair_counter.items():
            G.add_edge(a, b, weight=int(wgt))
        Path(out_graphml).parent.mkdir(parents=True, exist_ok=True)
        nx.write_graphml(G, out_graphml)


__all__ = ['load_tokens', 'build_cooccurrence_matrix', 'extract_top_pairs', 'search_term_cooccurrence', 'build_graph_and_export']
