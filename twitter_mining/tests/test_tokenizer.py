import pytest
from tokenizer import tokenize, preprocess


def test_tokenize_basic():
    txt = "Hello @user #tag https://example.com :) 1,000.50 don't"
    toks = tokenize(txt)
    assert '@user' in toks
    assert '#tag' in toks
    assert 'https://example.com' in toks


def test_preprocess_lowercase():
    txt = ":) HELLO World"
    toks = preprocess(txt, lowercase=True)
    assert 'hello' in toks
    assert ':)' in toks
