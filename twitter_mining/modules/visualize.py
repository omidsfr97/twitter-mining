"""
Visualization utilities (modules implementation).

Provides: plot_terms(input_path, top_n, out_dir, wordcloud=False)
"""
from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Iterable

try:
    import matplotlib.pyplot as plt
except Exception:
    plt = None

try:
    import pandas as pd
except Exception:
    pd = None

try:
    from wordcloud import WordCloud
except Exception:
    WordCloud = None

__all__ = ['plot_terms', 'plot_term_frequency', 'time_series_plot', 'make_wordcloud']

def load_tokenized(path: str) -> Iterable[dict]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    with p.open('r', encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                logging.warning('Skipping malformed JSON line')


def top_terms_from_tokens(token_iter: Iterable[dict], top_n: int = 20) -> Counter:
    cnt = Counter()
    for obj in token_iter:
        toks = obj.get('tokens') or []
        if isinstance(toks, list):
            cnt.update(toks)
    return cnt


def plot_term_frequency(counter: Counter, top_n: int, out_dir: Path, fname: str = 'term_freq.png'):
    if plt is None:
        raise RuntimeError('matplotlib not available')
    out_dir.mkdir(parents=True, exist_ok=True)
    most = counter.most_common(top_n)
    if not most:
        logging.info('No terms to plot')
        return
    labels, freqs = zip(*most)
    plt.figure(figsize=(10, 6))
    plt.bar(range(len(labels)), freqs, color='C0')
    plt.xticks(range(len(labels)), labels, rotation=45, ha='right')
    plt.tight_layout()
    path = out_dir / fname
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'Term frequency chart saved to {path}')


def time_series_plot(tokenized_iter: Iterable[dict], out_dir: Path, fname: str = 'timeseries.png'):
    if pd is None or plt is None:
        raise RuntimeError('pandas and matplotlib are required for time series plot')
    timestamps = []
    for obj in tokenized_iter:
        ts = obj.get('created_at') or obj.get('timestamp')
        if ts:
            try:
                timestamps.append(pd.to_datetime(ts))
            except Exception:
                continue
    if not timestamps:
        logging.info('No timestamps found for time series')
        return
    s = pd.Series(1, index=pd.DatetimeIndex(timestamps))
    counts = s.resample('1Min').sum().fillna(0)
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(10, 4))
    counts.plot()
    plt.xlabel('Time')
    plt.ylabel('Tweets per minute')
    plt.tight_layout()
    path = out_dir / fname
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'Time series chart saved to {path}')


def make_wordcloud(counter: Counter, out_dir: Path, fname: str = 'wordcloud.png', top_n: int = 200):
    if WordCloud is None:
        raise RuntimeError('wordcloud package not available')
    out_dir.mkdir(parents=True, exist_ok=True)
    freqs = dict(counter.most_common(top_n))
    wc = WordCloud(width=1200, height=600, background_color='white', collocations=False)
    img = wc.generate_from_frequencies(freqs)
    path = out_dir / fname
    img.to_file(str(path))
    print(f'Wordcloud written to {path}')


def plot_terms(input_path: str, top_n: int, out_dir: str, wordcloud: bool = False):
    objs = list(load_tokenized(input_path))
    counter = top_terms_from_tokens(iter(objs), top_n)
    outp = Path(out_dir)
    try:
        plot_term_frequency(counter, top_n, outp)
    except Exception as e:
        logging.warning('Could not plot term frequency: %s', e)
    try:
        time_series_plot(iter(objs), outp)
    except Exception as e:
        logging.warning('Could not plot time series: %s', e)
    if wordcloud:
        try:
            make_wordcloud(counter, outp)
        except Exception as e:
            logging.warning('Could not create wordcloud: %s', e)


