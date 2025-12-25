from modules.cooccurrence import build_from_file, top_pairs


def test_cooccurrence_small(tmp_path):
    data = [
        {'tokens': ['covid', 'vaccine', 'health']},
        {'tokens': ['covid', 'vaccine']},
        {'tokens': ['health', 'policy']},
    ]
    p = tmp_path / 'test.jsonl'
    p.write_text('\n'.join([json.dumps(d, ensure_ascii=False) for d in data]), encoding='utf-8')
    com, pair_counter, total = build_from_file(str(p))
    assert total == 3
    top = top_pairs(pair_counter, 5)
    assert any(('covid', 'vaccine') == pair for pair, cnt in top)
