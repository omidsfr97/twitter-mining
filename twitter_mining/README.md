# Twitter Mining — Quick Overview

A compact, professional overview of the Twitter Mining toolkit. This repository is a modular Python toolkit for collecting, preprocessing, analyzing, and visualizing Twitter data, with first-class support for English and Persian (Farsi). Use `main.py` as the command-line interface (CLI).

Badges
------
- Build: N/A
- Python: >=3.10
- License: MIT

Key features
------------
- Dual-language support: English & Persian (tokenization, stopwords, analysis, visualization)
- CSV → JSONL conversion with automatic text-column and dialect detection
- Tokenization, term-frequency, bigrams, and co-occurrence network export
- PMI-based sentiment analysis with configurable seed lists
- Visual outputs: charts, wordclouds, and network graphs
- Geo export: GeoJSON and Leaflet-ready outputs

Installation
------------
Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional: download NLTK stopwords

```bash
python -c "import nltk; nltk.download('stopwords')"
```

Quick start
-----------
Convert CSV to JSONL (auto-detects text column):

```bash
python main.py csv2jsonl --input tweets.csv --output tweets.jsonl --text-column tweet_text
```

Preprocess (tokenize):

```bash
python main.py preprocess --input tweets.jsonl --output tokens.jsonl --lang en
```

Analyze top terms:

```bash
python main.py analyze --input tokens.jsonl --top 30 --out outputs/
```

Visualize (wordcloud):

```bash
python main.py visualize --input tokens.jsonl --wordcloud --out outputs/
```

Sentiment analysis (PMI-based):

```bash
python main.py sentiment --input tokens.jsonl --lang en --out outputs/
```

Repository structure
--------------------
- `main.py` — CLI entrypoint
- `modules/` — core modules (`tokenizer`, `preprocess`, `term_analysis`, `cooccurrence`, `visualize`, `sentiment`, `geo`, `csv_loader`)
- `lexicons/` — stopwords and seed word lists
- `data/` — sample data
- `tests/` — unit tests
- `README_FULL.md` / `README_FULL_FA.md` — full documentation


Contributing
------------
Contributions are welcome. Open issues for bugs or feature requests and submit PRs against `main`. Prefer small commits, tests for new features, and clear PR descriptions.

Links
-----
- Full English documentation: [README_FULL.md](README_FULL.md)
- Full Persian documentation: [README_FULL_FA.md](README_FULL_FA.md)


License
-------
This project is released under the MIT License. See the LICENSE file for details.
