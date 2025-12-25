import json
from sentiment_analysis import semantic_orientation
from collections import Counter


def test_semantic_orientation_simple():
    # simple df and pair data
    df = Counter({'good': 2, 'bad': 2, 'vaccine': 3})
    pair = Counter({('good', 'vaccine'): 2, ('bad', 'vaccine'): 1})
    total_docs = 3
    pos = ['good']
    neg = ['bad']
    so = semantic_orientation(df, pair, total_docs, pos, neg)
    assert 'vaccine' in so
