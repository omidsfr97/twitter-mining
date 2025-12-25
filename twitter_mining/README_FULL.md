# Twitter Mining — Full Documentation (English)

Table of contents
-----------------
1. Project overview
2. Architecture and data pipeline
3. Modules (detailed)
4. CLI reference (all commands)
5. Advanced usage examples
6. Algorithms and implementation notes
7. Performance and limitations
8. FAQ & Troubleshooting
9. Example outputs (described)
10. Roadmap

1. Project overview
-------------------
Twitter Mining is a modular Python toolkit for collecting, preprocessing, analyzing, and visualizing Twitter data. The project provides language-aware components designed specifically to support both English and Persian (Farsi) text processing, including tokenization tuned for Persian Unicode ranges, customizable stopword lists, co-occurrence and network export, and PMI-based sentiment analysis.

Goals:
- Provide an end-to-end CLI-driven pipeline: ingest (CSV/JSONL) → preprocess → analyze → visualize → export
- Support bilingual workflows (English & Persian) with minimal configuration
- Offer reproducible outputs suitable for research and small production tasks

2. Architecture and data pipeline
---------------------------------
High-level data flow (ASCII diagram):

CSV/JSONL input
	 |
	 v
	csv_loader (CSV → JSONL)
	 |
	 v
	preprocess (JSONL → tokenized JSONL)
	 |
	 v
	term_analysis / cooccurrence / sentiment
	 |
	 v
	visualize / geo export / graph export

Each stage is implemented as a separate module under `modules/` and is callable via `main.py` subcommands.

3. Modules (detailed)
---------------------
modules/tokenizer.py
- Function: split raw tweet text into tokens (words, hashtags, mentions, URLs, emojis)
- Features:
	- English tokenization rules (punctuation splitting, contractions handling)
	- Persian-aware regex (Unicode range U+0600–U+06FF and zero-width joiners U+200C–U+200F)
	- Normalization: remove zero-width chars, optional lowercasing, optional diacritic stripping

modules/preprocess.py
- Function: read JSONL tweets and output tokenized JSONL with fields such as: `id`, `text`, `tokens`, `lang`, `timestamp` (if present)
- Features:
	- `--lang` parameter to set processing rules for `en` or `fa`
	- Optionally preserve raw text and metadata
	- Removes or normalizes non-text tokens based on flags (remove_urls, keep_hashtags)

modules/term_analysis.py
- Function: compute term frequencies, top-k terms, bigrams, and export CSV/JSON summaries
- Features:
	- Custom stopword loading from `lexicons/`
	- Language-aware token filters
	- Bigram co-occurrence counts and ranking

modules/cooccurrence.py
- Function: compute co-occurrence matrix of terms and export graph formats
- Features:
	- Sliding-window co-occurrence or document-level co-occurrence
	- Export to GraphML/GML for downstream network analysis

modules/visualize.py
- Function: create static visualizations (matplotlib/wordcloud)
- Features:
	- Frequency bars, time-series plots, and PNG exports
	- Wordcloud generation with language-appropriate fonts (user must provide fonts supporting Persian)

modules/sentiment.py
- Function: compute PMI-based semantic orientation for terms relative to positive/negative seed sets
- Algorithm overview:
	- Compute co-occurrence statistics between candidate terms and seed terms
	- Use PMI(term, seed) = log( P(term,seed) / (P(term)*P(seed)) )
	- Compute average PMI to positive seeds minus average PMI to negative seeds as sentiment score
	- Normalize scores and export CSV with term-level sentiment
	- Seed lists are stored in `lexicons/positive-words.txt` and `lexicons/negative-words.txt`

modules/geo.py
- Function: extract geo fields from tweets and export GeoJSON, plus helper for Leaflet HTML generation

modules/csv_loader.py
- Function: robust CSV ingestion and conversion to JSONL
- Features:
	- `csv.Sniffer()` dialect detection
	- Attempts to auto-detect text column from a fallback list
	- Encoding parameter and per-row validation

4. CLI reference (all commands)
--------------------------------
General pattern: `python main.py <command> [options]`

csv2jsonl
- Description: Convert CSV files to JSONL where each row becomes a JSON object with at least a `text` field
- Options:
	- `--input` (path) — input CSV
	- `--output` (path) — output JSONL
	- `--text-column` (string) — explicit text column name (optional)
	- `--encoding` — file encoding (default UTF-8)
	- `--overwrite` — overwrite existing output

preprocess
- Description: Tokenize JSONL tweets and emit tokenized JSONL
- Options:
	- `--input` — input JSONL
	- `--output` — output JSONL
	- `--lang` — `en` or `fa`
	- `--remove-urls` — remove URLs from tokens
	- `--keep-hashtags` — keep hashtag tokens

analyze
- Description: Term frequency, bigrams, and term summary
- Options:
	- `--input` — tokenized JSONL
	- `--top` — top-k terms
	- `--out` — output folder
	- `--csv` — write CSV summary
	- `--lang` — language for stopwords

visualize
- Description: Create charts/wordclouds
- Options:
	- `--input` — tokenized JSONL
	- `--top` — top-k terms
	- `--wordcloud` — produce wordcloud image
	- `--out` — output folder
	- `--lang` — language

sentiment
- Description: PMI-based semantic orientation
- Options:
	- `--input` — tokenized JSONL
	- `--out` — output folder
	- `--lang` — language
	- `--pos-seed` / `--neg-seed` — optional custom seed lists

cooccurrence
- Description: Compute co-occurrence counts and export network
- Options:
	- `--input`, `--top`, `--window`, `--export-graph`, `--out`

geo
- Description: Extract locations and export GeoJSON

collect (legacy)
- Description: helper for Twitter API collection; requires API keys and environment setup

5. Advanced usage examples
--------------------------
Example: Full pipeline for Persian tweets

```bash
python main.py csv2jsonl --input data/persian.csv --output data/persian.jsonl --text-column text
python main.py preprocess --input data/persian.jsonl --output data/persian_tokens.jsonl --lang fa
python main.py analyze --input data/persian_tokens.jsonl --lang fa --top 50 --out outputs/
python main.py sentiment --input data/persian_tokens.jsonl --lang fa --out outputs/
python main.py visualize --input data/persian_tokens.jsonl --wordcloud --out outputs/
```

6. Algorithms and implementation notes
-------------------------------------
PMI-based sentiment (summary):
- PMI(term,seed) is estimated from co-occurrence counts within windows or documents.
- Use add-one smoothing or minimum-frequency thresholds to avoid division-by-zero and noisy PMI values.
- Score(term) = mean(PMI(term,pos_seeds)) − mean(PMI(term,neg_seeds)).

Stopword handling:
- Stopwords are loaded from `lexicons/` for each language. Users can provide custom stopword files.

7. Performance and limitations
------------------------------
- Performance depends on dataset size: tokenization and counting scale linearly, while co-occurrence (windowed) can be heavier.
- Large corpora (>1M tweets) may require batching, sparse matrix representations, or an out-of-core approach.
- Wordclouds and plotting may require fonts that support Persian; provide TTF fonts if needed.

8. FAQ & Troubleshooting
-------------------------
Q: CSV text column not detected?
A: Use `--text-column` to explicitly specify the column name. Ensure encoding is correct.

Q: Persian tokens appear broken in wordclouds?
A: Use a font with Persian glyphs and pass that font path to visualization options (not present by default).

Q: Sentiment scores noisy?
A: Increase co-occurrence window, raise frequency thresholds, or add more seed terms.

9. Example outputs (described)
-----------------------------
- `terms_summary.json` — JSON list of top terms with counts and normalized frequencies
- `term_freq.png` — bar chart of top N terms
- `wordcloud.png` — wordcloud image with relative sizes by frequency
- `sentiment_scores.csv` — CSV with terms and PMI-based scores
- `network.graphml` — graph of top co-occurring terms

10. Roadmap
-----------
- Add Arabic support and improved morphological handling for Persian
- Add optional transformer-based sentiment classifier
- Add streaming ingestion and incremental co-occurrence updates

Contact & contribution
----------------------
Please open issues for bugs and feature requests. Pull requests are welcome—follow repository coding standards and include tests for new functionality.


Acknowledgements
----------------
This project uses standard Python libraries and optionally leverages `nltk`, `matplotlib`, `wordcloud`, and `networkx` for enhanced functionality.
General pattern: `python main.py <command> [options]`


License
-------
This project is released under the MIT License. See the LICENSE file for details.
