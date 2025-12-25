"""
Term analysis module.

Provides token loading and analysis functions: term counts, hashtags,
mentions, meaningful terms and bigrams. Exposes `analyze_file` for main CLI.
"""
import json
import logging
import string
from collections import Counter
from pathlib import Path
from typing import Iterable, List, Set, Tuple, Dict, Any

try:
    import nltk
    from nltk.corpus import stopwords
except Exception:
    nltk = None
    stopwords = None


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


def _load_custom_stopwords(filepath: str) -> Set[str]:
    """Load stopwords from a file (one per line, comments prefixed with ;)."""
    words = set()
    p = Path(filepath)
    if not p.exists():
        return words
    try:
        with p.open('r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith(';'):
                    continue
                words.add(line)
    except Exception as e:
        logging.warning(f"Could not load custom stopwords from {filepath}: {e}")
    return words


def get_stopwords(lang: str = 'english') -> Set[str]:
    """Get stopwords for a given language. Supports 'english', 'fa'/'farsi'/'persian'."""
    lang = lang.lower()
    lang_map = {'en': 'english', 'english': 'english', 'fa': 'farsi', 'farsi': 'farsi', 'persian': 'farsi'}
    lang_key = lang_map.get(lang, lang)

    extra = set(['rt', 'via', '…', '«', '»'])
    punctuation = set(string.punctuation)

    # Persian-specific handling
    if lang_key == 'farsi':
        persian_file = Path(__file__).parent.parent / 'lexicons' / 'persian-stopwords.txt'
        persian_stops = _load_custom_stopwords(str(persian_file))
        if persian_stops:
            return persian_stops.union(extra).union(punctuation)
        logging.warning("Persian stopwords file not found, using fallback")
        # Fallback Persian stopwords
        fallback = {
            'و', 'در', 'به', 'از', 'برای', 'با', 'یک', 'این', 'آن', 'است', 
            'اینجا', 'آنجا', 'کردم', 'کند', 'شد', 'شده', 'نیست', 'نمی',
            'من', 'تو', 'او', 'ما', 'شما', 'آنها', 'ال', 'را', 'تا',
            'یا', 'اما', 'لیکن', 'اگر', 'زیرا', 'چون', 'هم'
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

    # English fallback
    fallback = {
        'a', 'an', 'the', 'and', 'or', 'if', 'in', 'on', 'for', 'to', 'is', 'it', 'of', 'that',
        'this', 'be', 'are', 'was', 'were', 'as', 'by', 'with', 'have', 'has', 'had', 'not'
    }
    return fallback.union(extra).union(punctuation)


def analyze(token_lists: Iterable[List[str]], stopword_lang: str = 'english') -> Dict[str, Any]:
    sw = get_stopwords(stopword_lang)

    counter_all = Counter()
    counter_hashtags = Counter()
    counter_mentions = Counter()
    counter_meaningful = Counter()
    counter_bigrams = Counter()

    total_tweets = 0
    total_tokens = 0

    for toks in token_lists:
        total_tweets += 1
        total_tokens += len(toks)

        lower_tokens = [t if t.startswith(':') or t == '<3' else t.lower() for t in toks]
        counter_all.update(lower_tokens)

        hashtags = [t for t in lower_tokens if t.startswith('#')]
        mentions = [t for t in lower_tokens if t.startswith('@')]
        counter_hashtags.update(hashtags)
        counter_mentions.update(mentions)

        meaningful = [t for t in lower_tokens if t and not t.startswith(('#', '@')) and t not in sw]
        counter_meaningful.update(meaningful)

        if len(meaningful) >= 2:
            for i in range(len(meaningful) - 1):
                bigram = (meaningful[i], meaningful[i + 1])
                counter_bigrams[bigram] += 1

    avg_tokens = (total_tokens / total_tweets) if total_tweets else 0.0

    return {
        'total_tweets': total_tweets,
        'total_tokens': total_tokens,
        'avg_tokens': avg_tokens,
        'counter_all': counter_all,
        'counter_hashtags': counter_hashtags,
        'counter_mentions': counter_mentions,
        'counter_meaningful': counter_meaningful,
        'counter_bigrams': counter_bigrams,
    }


def analyze_file(input_path: str, stopword_lang: str = 'english') -> Dict[str, Any]:
    token_iter = load_tokens(input_path)
    return analyze(token_iter, stopword_lang=stopword_lang)


__all__ = ['analyze_file', 'analyze', 'load_tokens']
