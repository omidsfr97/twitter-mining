import os
import sys
import json
import argparse
import urllib.parse
import logging
from typing import Iterable, Dict, Any
from pathlib import Path
from collections import Counter

try:
    import tweepy
except Exception:
    tweepy = None

from dotenv import load_dotenv

from modules.tokenizer import preprocess as tokenize_preprocess
from modules import preprocess as mod_preprocess
from modules import term_analysis as mod_term
from modules import cooccurrence as mod_co
from modules import visualize as mod_vis
from modules import sentiment as mod_sent
from modules import geo as mod_geo
from modules import csv_loader as mod_csv


load_dotenv()


def _get_env(name_variants):
    for name in name_variants:
        v = os.getenv(name)
        if v:
            return v
    return None


def validate_and_decode_token(token: str) -> str:
    if not token:
        return token
    if '%' in token:
        try:
            return urllib.parse.unquote(token)
        except Exception:
            return token
    return token


def get_twitter_clients():
    """Return a tuple (client_v2, api_v1). One of them may be None depending on available credentials."""
    BEARER = validate_and_decode_token(_get_env(['BEARER_TOKEN', 'bearer_token']))

    consumer_key = validate_and_decode_token(_get_env(['CONSUMER_KEY', 'consumer_key', 'COSTUMER_KEY', 'costumer_key']))
    consumer_secret = validate_and_decode_token(_get_env(['CONSUMER_SECRET', 'consumer_secret']))
    access_token = validate_and_decode_token(_get_env(['ACCESS_TOKEN', 'access_token']))
    access_secret = validate_and_decode_token(_get_env(['ACCESS_SECRET', 'access_secret']))

    client_v2 = None
    api_v1 = None

    if BEARER:
        try:
            client_v2 = tweepy.Client(bearer_token=BEARER, consumer_key=consumer_key, consumer_secret=consumer_secret,
                                      access_token=access_token, access_token_secret=access_secret, wait_on_rate_limit=True)
        except Exception as e:
            logging.warning(f"Couldn't create v2 Client: {e}")

    if consumer_key and consumer_secret and access_token and access_secret:
        try:
            auth = tweepy.OAuth1UserHandler(consumer_key, consumer_secret, access_token, access_secret)
            api_v1 = tweepy.API(auth, wait_on_rate_limit=True)
            try:
                api_v1.verify_credentials()
            except Exception as e:
                logging.warning(f"v1.1 auth verify failed: {e}")
        except Exception as e:
            logging.warning(f"Couldn't create v1 API client: {e}")

    if not client_v2 and not api_v1:
        logging.error("No usable Twitter credentials found in environment. Check your .env.")
        return None, None

    return client_v2, api_v1


def save_jsonl(items: Iterable[Dict[str, Any]], filepath: str):
    """Append iterable of dicts to a JSONL file (one JSON object per line)."""
    with open(filepath, 'a', encoding='utf-8') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False))
            f.write('\n')


def collect_with_v2(client: Any, query: str, max_tweets: int = 1000):
    kwargs = {
        'query': query,
        'max_results': 100,
        'tweet_fields': ['id', 'text', 'author_id', 'created_at', 'lang', 'public_metrics', 'conversation_id'],
        'expansions': ['author_id'],
        'user_fields': ['id', 'username', 'name']
    }

    collected = 0
    paginator = tweepy.Paginator(client.search_recent_tweets, **kwargs)
    for page in paginator:
        if page is None:
            break
        data = []
        try:
            data = page.data or []
        except Exception:
            data = []
        for tw in data:
            collected += 1
            out = tw.data if hasattr(tw, 'data') else tw._json if hasattr(tw, '_json') else tw
            yield out
            if collected >= max_tweets:
                return


def collect_with_v1(api: Any, query: str, max_tweets: int = 1000):
    collected = 0
    try:
        for status in tweepy.Cursor(api.search_tweets, q=query, tweet_mode='extended', lang='').items():
            collected += 1
            yield status._json
            if collected >= max_tweets:
                return
    except Exception as e:
        logging.error(f"Error during v1 collection: {e}")


def run_collector(query: str, max_tweets: int, out_path: str):
    client_v2, api_v1 = get_twitter_clients()
    if client_v2:
        logging.info("Using Twitter API v2 (bearer token). Collecting...")
        gen = collect_with_v2(client_v2, query, max_tweets=max_tweets)
    elif api_v1:
        logging.info("Using Twitter API v1.1 (OAuth1). Collecting...")
        gen = collect_with_v1(api_v1, query, max_tweets=max_tweets)
    else:
        raise RuntimeError("No Twitter client available")

    batch = []
    batch_size = 100
    total = 0
    for item in gen:
        batch.append(item)
        if len(batch) >= batch_size:
            save_jsonl(batch, out_path)
            total += len(batch)
            logging.info(f"Saved {total} tweets to {out_path}")
            batch = []
    if batch:
        save_jsonl(batch, out_path)
        total += len(batch)
        logging.info(f"Saved {total} tweets to {out_path}")


def run_preprocess(input_path: str, output_path: str, lowercase: bool = True, stats: bool = False):
    """Read JSONL `input_path`, extract `text`, tokenize with `tokenize_preprocess`, write tokens to `output_path`."""
    p_in = Path(input_path)
    p_out = Path(output_path)
    p_out.parent.mkdir(parents=True, exist_ok=True)

    total = 0
    total_tokens = 0
    counter = Counter()

    with p_in.open('r', encoding='utf-8') as inf, p_out.open('w', encoding='utf-8') as outf:
        for line in inf:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                logging.warning('Skipping malformed JSON line')
                continue
            text = obj.get('text')
            if not isinstance(text, str):
                logging.warning('Skipping line without `text` field or non-string text')
                continue
            tokens = tokenize_preprocess(text, lowercase=lowercase)
            total += 1
            total_tokens += len(tokens)
            counter.update(tokens)
            out_obj = {'tokens': tokens}
            outf.write(json.dumps(out_obj, ensure_ascii=False) + '\n')

    if stats:
        avg = (total_tokens / total) if total else 0.0
        print('Tweets processed:', total)
        print('Average tokens per tweet:', f"{avg:.2f}")
        print('Top 20 tokens:')
        for token, freq in counter.most_common(20):
            print(f"  {token}: {freq}")


def main():
    parser = argparse.ArgumentParser(description='Twitter mining: collect + preprocess (unified)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    parser.add_argument('--quiet', action='store_true', help='Quiet mode (override verbose)')
    sub = parser.add_subparsers(dest='command', required=True)

    # Collect subcommand
    c = sub.add_parser('collect', help='Collect tweets using Twitter API')
    group = c.add_mutually_exclusive_group(required=True)
    group.add_argument('-q', '--query', help='Single search query (Twitter query syntax)')
    group.add_argument('-H', '--hashtags', help='Comma-separated list of hashtags (without #)')
    group.add_argument('-f', '--hashtags-file', help='File with one hashtag per line (without #)')
    c.add_argument('-n', '--max', type=int, default=1000, help='Maximum number of tweets to collect per query/hashtag')
    c.add_argument('-o', '--out', default=None, help='Output JSONL file path for single query. For hashtags files are created under `data/`')
    c.add_argument('--lang', default=None, help='Optional language filter (e.g., en, fa)')

    # Preprocess subcommand
    p = sub.add_parser('preprocess', help='Preprocess JSONL tweets to tokens JSONL')
    p.add_argument('--input', '-i', required=True, help='Input JSONL file with tweets')
    p.add_argument('--output', '-o', required=True, help='Output JSONL file path for tokens')
    p.add_argument('--no-lowercase', action='store_true', help='Do not lowercase tokens')
    p.add_argument('--keep-punct', action='store_true', help='Keep punctuation tokens (default: remove)')
    p.add_argument('--remove-stopwords', action='store_true', help='Remove stopwords (default: keep)')
    p.add_argument('--min-token-length', type=int, default=2, help='Minimum token length (default: 2)')
    p.add_argument('--stats', action='store_true', help='Print basic token statistics after processing')
    p.add_argument('--lang', default='english', help='Language for tokenization (english, fa/farsi/persian)')

    # CSV to JSONL converter subcommand
    csv = sub.add_parser('csv2jsonl', help='Convert CSV file to JSONL format')
    csv.add_argument('--input', '-i', required=True, help='Input CSV file')
    csv.add_argument('--output', '-o', required=True, help='Output JSONL file')
    csv.add_argument('--text-column', default='text', help='Column name containing tweet text (default: text)')
    csv.add_argument('--encoding', default='utf-8', help='File encoding (default: utf-8)')
    csv.add_argument('--overwrite', action='store_true', help='Overwrite existing output file')

    # Analyze subcommand
    a = sub.add_parser('analyze', help='Analyze term frequencies from tokenized JSONL')
    a.add_argument('--input', '-i', required=True, help='Input tokens JSONL')
    a.add_argument('--top', '-t', type=int, default=20, help='Top N items')
    a.add_argument('--out', '-o', help='Optional directory to save JSON/CSV output')
    a.add_argument('--csv', action='store_true', help='Also export CSVs for frequencies/bigrams')
    a.add_argument('--lang', default='english', help='Language for analysis (english, fa/farsi/persian)')

    # Visualize subcommand
    v = sub.add_parser('visualize', help='Create visualizations (bar, timeseries, wordcloud)')
    v.add_argument('--input', '-i', required=True, help='Input tokens JSONL')
    v.add_argument('--top', '-t', type=int, default=20, help='Top N terms')
    v.add_argument('--out', '-o', default='outputs', help='Output directory')
    v.add_argument('--wordcloud', action='store_true', help='Generate wordcloud')
    v.add_argument('--lang', default='english', help='Language for analysis (english, fa/farsi/persian)')

    # Sentiment subcommand
    s = sub.add_parser('sentiment', help='Compute PMI-based semantic orientation')
    s.add_argument('--input', '-i', required=True, help='Input tokens JSONL')
    s.add_argument('--lexicons', default='lexicons', help='Directory containing positive-words.txt and negative-words.txt')
    s.add_argument('--top', '-t', type=int, default=20, help='Top N terms to show')
    s.add_argument('--out', '-o', help='CSV output for sentiment scores')
    s.add_argument('--lang', default='english', help='Language (english, fa/farsi/persian)')

    # Geo subcommand
    g = sub.add_parser('geo', help='Export geo-located tweets to GeoJSON and map')
    g.add_argument('--input', '-i', required=True, help='Input raw tweets JSONL')
    g.add_argument('--out', '-o', default='outputs', help='Output directory')
    g.add_argument('--export-graph', action='store_true', help='Also export cooccurrence graph if token file found')


    args = parser.parse_args()

    # configure logging verbosity
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    if args.quiet:
        logging.getLogger().setLevel(logging.WARNING)

    try:
        if args.command == 'collect':
            if args.query:
                out_path = args.out or 'data/tweets.jsonl'
                run_collector(args.query if args.query else '', args.max, out_path)
                print(f"Saved results to {out_path}")
                return

            tags = []
            if args.hashtags:
                tags = [t.strip().lstrip('#') for t in args.hashtags.split(',') if t.strip()]
            elif args.hashtags_file:
                with open(args.hashtags_file, 'r', encoding='utf-8') as fh:
                    for line in fh:
                        t = line.strip()
                        if not t:
                            continue
                        tags.append(t.lstrip('#'))

            if not tags:
                print('No hashtags found. Use -H or -f to provide hashtags.')
                sys.exit(1)

            os.makedirs('data', exist_ok=True)

            def sanitize_tag(tag: str) -> str:
                keep = []
                for ch in tag:
                    if ch.isalnum() or ch in ('-', '_'):
                        keep.append(ch)
                    else:
                        keep.append('_')
                return ''.join(keep)

            for tag in tags:
                san = sanitize_tag(tag)
                q = f"#{tag} -is:retweet"
                if args.lang:
                    q = f"{q} lang:{args.lang}"
                out_path = os.path.join('data', f"{san}_tweets.jsonl")
                print(f"Collecting for hashtag: #{tag} -> {out_path}")
                run_collector(q, args.max, out_path)

        elif args.command == 'csv2jsonl':
            try:
                count = mod_csv.csv_to_jsonl(
                    args.input, args.output,
                    text_column=args.text_column,
                    encoding=args.encoding,
                    overwrite=args.overwrite
                )
                print(f"✓ Converted {count} rows from CSV to JSONL: {args.output}")
            except Exception as e:
                logging.error(f"CSV conversion failed: {e}")
                sys.exit(1)

        elif args.command == 'preprocess':
            lowercase = not args.no_lowercase
            remove_punct = not args.keep_punct
            remove_stopwords = args.remove_stopwords
            min_token_length = args.min_token_length
            lang = getattr(args, 'lang', 'english')
            # Note: tokenizer uses language for regex patterns; pass if needed
            mod_preprocess.run_preprocess(args.input, args.output, lowercase=lowercase, remove_punct=remove_punct, 
                                         remove_stopwords=remove_stopwords, stopword_lang=lang, 
                                         min_token_length=min_token_length, stats=args.stats)

        elif args.command == 'analyze':
            lang = getattr(args, 'lang', 'english')
            res = mod_term.analyze_file(args.input, stopword_lang=lang)
            # Print summary
            print(f"Tweets processed: {res['total_tweets']}")
            print(f"Average tokens per tweet: {res['avg_tokens']:.2f}")
            print(f"\nTop {args.top} tokens:")
            for token, freq in res['counter_all'].most_common(args.top):
                print(f"  {token}: {freq}")

            # Save results if requested
            if args.out:
                outdir = Path(args.out)
                outdir.mkdir(parents=True, exist_ok=True)
                outp = outdir / 'terms_summary.json'
                with outp.open('w', encoding='utf-8') as fo:
                    json.dump({
                        'total_tweets': res['total_tweets'],
                        'avg_tokens': res['avg_tokens'],
                        'top_tokens': res['counter_all'].most_common(args.top),
                        'top_hashtags': res['counter_hashtags'].most_common(args.top),
                        'top_meaningful': res['counter_meaningful'].most_common(args.top),
                    }, fo, ensure_ascii=False, indent=2)
                logging.info('Results written to %s', outp)

                # CSV exports
                if args.csv:
                    import csv
                    # export term frequencies
                    tf_csv = outdir / 'term_frequencies.csv'
                    with tf_csv.open('w', encoding='utf-8', newline='') as fh:
                        w = csv.writer(fh)
                        w.writerow(['term', 'count'])
                        for term, cnt in res['counter_all'].most_common():
                            w.writerow([term, cnt])
                    logging.info('Term frequencies CSV written to %s', tf_csv)

                    # bigrams
                    bg_csv = outdir / 'bigrams.csv'
                    with bg_csv.open('w', encoding='utf-8', newline='') as fh:
                        w = csv.writer(fh)
                        w.writerow(['term1', 'term2', 'count'])
                        for (a, b), cnt in res['counter_bigrams'].most_common():
                            w.writerow([a, b, cnt])
                    logging.info('Bigrams CSV written to %s', bg_csv)

            # graph export
            if hasattr(args, 'export_graph') and args.export_graph and args.out:
                try:
                    outdir = Path(args.out)
                    toks = list(mod_co.load_tokens(args.input))
                    com, pair_counter, total = mod_co.build_cooccurrence_matrix(toks, stopword_lang=lang)
                    edgelist_path = outdir / 'cooccurrence_edgelist.csv'
                    graphml_path = outdir / 'cooccurrence.graphml'
                    mod_co.build_graph_and_export(pair_counter, out_graphml=str(graphml_path), out_edgelist=str(edgelist_path))
                    logging.info('Co-occurrence graph exported to %s and %s', edgelist_path, graphml_path)
                except Exception as e:
                    logging.warning('Could not export graph: %s', e)

        elif args.command == 'visualize':
            lang = getattr(args, 'lang', 'english')
            try:
                outdir = Path(args.out)
                outdir.mkdir(parents=True, exist_ok=True)
                mod_vis.plot_terms(args.input, args.top, args.out, wordcloud=args.wordcloud)
                logging.info(f'Visualizations saved to {args.out}')
            except Exception as e:
                logging.warning('Visualization failed: %s', e)

        elif args.command == 'sentiment':
            lang = getattr(args, 'lang', 'english')
            try:
                toks = list(mod_co.load_tokens(args.input))
                com, pair_counter, total = mod_co.build_cooccurrence_matrix(toks, stopword_lang=lang)
                df, total_docs = mod_sent.compute_document_frequencies(toks, stopwords_lang=lang)
                pos_seeds, neg_seeds = mod_sent.load_lexicons(args.lexicons)
                so = mod_sent.semantic_orientation(df, pair_counter, total_docs, pos_seeds, neg_seeds)

                # Print results
                sorted_so = sorted(so.items(), key=lambda x: x[1], reverse=True)
                print(f'\nTop {args.top} positive-oriented terms:')
                for term, score in sorted_so[:args.top]:
                    print(f'  {term}: {score:.4f}')
                print(f'\nTop {args.top} negative-oriented terms:')
                for term, score in sorted_so[-args.top:]:
                    print(f'  {term}: {score:.4f}')

                # Save to CSV if requested
                if args.out:
                    outdir = Path(args.out)
                    outdir.mkdir(parents=True, exist_ok=True)
                    csvp = outdir / 'sentiment_scores.csv'
                    with csvp.open('w', encoding='utf-8') as fo:
                        fo.write('term,semantic_orientation\n')
                        for term, score in sorted_so:
                            fo.write(f'{term},{score:.6f}\n')
                    print(f'Sentiment scores saved to {csvp}')
            except Exception as e:
                logging.error(f'Sentiment analysis failed: {e}')
                sys.exit(1)

        elif args.command == 'geo':
            outdir = Path(args.out)
            outdir.mkdir(parents=True, exist_ok=True)
            geo_path = outdir / 'geo_data.json'
            map_path = outdir / 'map.html'
            mod_geo.export_geojson(args.input, str(geo_path), str(map_path))
            print(f'Geo JSON and map written to {outdir}')

    except Exception as e:
        logging.error(f"Operation failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    main()

