"""
Preprocess module.

Provides `run_preprocess(input, output, lowercase, remove_punct, remove_stopwords, stopword_lang, stats)` 
which reads a JSONL file of tweets, extracts `text`, tokenizes using `modules.tokenizer`,
optionally removes stopwords, and writes a JSONL file with `tokens` lists.
"""
import json
import logging
from collections import Counter
from pathlib import Path
from typing import Iterable, Set

from .tokenizer import preprocess as tokenize_preprocess
from . import term_analysis as mod_term


def get_stopwords_set(lang: str = 'english') -> Set[str]:
	"""Get stopwords for a given language as a set for fast lookup."""
	try:
		stopwords = mod_term.get_stopwords(lang)
		return set(stopwords) if stopwords else set()
	except Exception:
		logging.warning("Could not load stopwords for language %s", lang)
		return set()


def _process_lines(lines: Iterable[str], lowercase: bool = True, remove_punct: bool = True, 
	remove_stopwords: bool = False, stopwords_set: Set[str] = None, min_token_length: int = 2):
	if stopwords_set is None:
		stopwords_set = set()
	
	for line in lines:
		line = line.strip()
		if not line:
			continue
		try:
			obj = json.loads(line)
		except json.JSONDecodeError:
			logging.warning("Skipping malformed JSON line")
			continue
		text = obj.get("text")
		if not isinstance(text, str):
			logging.warning("Skipping line without `text` field or non-string text")
			continue
		tokens = tokenize_preprocess(text, lowercase=lowercase, remove_punct=remove_punct)
		
		# Remove stopwords if requested
		if remove_stopwords and stopwords_set:
			tokens = [t for t in tokens if t.lower() not in stopwords_set]
		
		# Filter for meaningful tokens:
		# - Must have minimum length (default 2)
		# - Must contain at least one alphanumeric character (not pure URLs/symbols)
		# - Exclude URLs (http, www, .co, etc)
		# - Exclude mentions (@) and hashtags (#)
		tokens = [
			t for t in tokens 
			if (len(t) >= min_token_length and 
				any(c.isalnum() for c in t) and
				not t.startswith('http') and
				not t.startswith('www') and
				not t.startswith('@') and
				not t.startswith('#') and
				'.co' not in t)
		]
		
		yield tokens

def run_preprocess(input_path: str, output_path: str, lowercase: bool = True, remove_punct: bool = True,
	remove_stopwords: bool = False, stopword_lang: str = 'english', min_token_length: int = 2, stats: bool = False):
	p_in = Path(input_path)
	p_out = Path(output_path)
	p_out.parent.mkdir(parents=True, exist_ok=True)

	# Load stopwords if needed
	stopwords_set = get_stopwords_set(stopword_lang) if remove_stopwords else set()

	total = 0
	total_tokens = 0
	counter = Counter()

	with p_in.open('r', encoding='utf-8') as inf, p_out.open('w', encoding='utf-8') as outf:
		for tokens in _process_lines(inf, lowercase=lowercase, remove_punct=remove_punct, 
			remove_stopwords=remove_stopwords, stopwords_set=stopwords_set, min_token_length=min_token_length):
			total += 1
			total_tokens += len(tokens)
			counter.update(tokens)
			out_obj = {"tokens": tokens}
			outf.write(json.dumps(out_obj, ensure_ascii=False) + "\n")

	if stats:
		avg = (total_tokens / total) if total else 0.0
		print("Tweets processed:", total)
		print("Average tokens per tweet:", f"{avg:.2f}")
		print("Top 20 tokens:")
		for token, freq in counter.most_common(20):
			print(f"  {token}: {freq}")

__all__ = ['run_preprocess', 'get_stopwords_set']
