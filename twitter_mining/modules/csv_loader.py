"""
CSV Loader module.

Provides functions to load tweets from CSV files and convert to JSONL format
for use with the rest of the pipeline.
"""
import csv
import json
import logging
from pathlib import Path
from typing import Iterable, Dict, Any, List, Optional

__all__ = ['load_csv', 'csv_to_jsonl']


def load_csv(csv_path: str, text_column: str = 'text', encoding: str = 'utf-8') -> Iterable[Dict[str, Any]]:
    """
    Load tweets from a CSV file and yield dictionaries with at least a 'text' field.
    
    Args:
        csv_path: Path to CSV file
        text_column: Name of the column containing tweet text (default: 'text')
        encoding: File encoding (default: 'utf-8')
    
    Yields:
        Dictionary with tweet data (at minimum contains 'text' key)
    """
    p = Path(csv_path)
    if not p.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    with p.open('r', encoding=encoding) as fh:
        try:
            # Try to detect dialect automatically
            sample = fh.read(8192)
            fh.seek(0)
            dialect = csv.Sniffer().sniff(sample)
            reader = csv.DictReader(fh, dialect=dialect)
        except csv.Error:
            # Fall back to default dialect
            fh.seek(0)
            reader = csv.DictReader(fh)
        
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or has no headers")
        
        # Check if text_column exists
        if text_column not in reader.fieldnames:
            logging.warning(
                f"Column '{text_column}' not found. Available columns: {reader.fieldnames}"
            )
            # Try common alternatives
            possible_cols = ['text', 'tweet', 'content', 'message', 'body']
            found_col = None
            for col in possible_cols:
                if col in reader.fieldnames:
                    found_col = col
                    logging.info(f"Using column '{found_col}' instead")
                    text_column = found_col
                    break
            if not found_col:
                raise ValueError(f"No suitable text column found. Available: {reader.fieldnames}")
        
        for row_num, row in enumerate(reader, start=2):  # start=2 because header is row 1
            if not row.get(text_column):
                logging.warning(f"Row {row_num}: Empty text field, skipping")
                continue
            
            # Create output object with all fields from CSV
            output = {k: v for k, v in row.items() if v}
            # Ensure 'text' field exists
            if 'text' not in output:
                output['text'] = output.pop(text_column)
            
            yield output


def csv_to_jsonl(csv_path: str, jsonl_output_path: str, text_column: str = 'text', 
                 encoding: str = 'utf-8', overwrite: bool = False) -> int:
    """
    Convert CSV file to JSONL format (one JSON object per line).
    
    Args:
        csv_path: Path to input CSV file
        jsonl_output_path: Path to output JSONL file
        text_column: Name of column containing text (default: 'text')
        encoding: File encoding (default: 'utf-8')
        overwrite: Whether to overwrite existing output file (default: False)
    
    Returns:
        Number of tweets written to JSONL
    """
    output_path = Path(jsonl_output_path)
    
    if output_path.exists() and not overwrite:
        raise FileExistsError(
            f"Output file already exists: {jsonl_output_path}. Set overwrite=True to overwrite."
        )
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    count = 0
    with output_path.open('w', encoding='utf-8') as outf:
        for tweet in load_csv(csv_path, text_column=text_column, encoding=encoding):
            outf.write(json.dumps(tweet, ensure_ascii=False) + '\n')
            count += 1
    
    logging.info(f"Converted {count} tweets from CSV to JSONL: {jsonl_output_path}")
    return count


def main():
    """CLI for CSV to JSONL conversion."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Convert CSV to JSONL format')
    parser.add_argument('--input', '-i', required=True, help='Input CSV file')
    parser.add_argument('--output', '-o', required=True, help='Output JSONL file')
    parser.add_argument('--text-column', default='text', help='CSV column name containing text (default: text)')
    parser.add_argument('--encoding', default='utf-8', help='File encoding (default: utf-8)')
    parser.add_argument('--overwrite', action='store_true', help='Overwrite existing output file')
    
    args = parser.parse_args()
    
    try:
        count = csv_to_jsonl(
            args.input,
            args.output,
            text_column=args.text_column,
            encoding=args.encoding,
            overwrite=args.overwrite
        )
        print(f"✓ Successfully converted {count} tweets")
    except Exception as e:
        logging.error(f"Conversion failed: {e}")
        raise


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    main()
