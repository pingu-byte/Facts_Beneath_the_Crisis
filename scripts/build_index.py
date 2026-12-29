"""Index a corpus with RAGatouille, using the same model and settings as the team's notebook.

    python scripts/build_index.py                              # uses data/corpus.parquet
    python scripts/build_index.py --corpus raw_data.parquet    # the team's full file

The corpus needs these columns: doc_id, event, text, source_type, unix_timestamp.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

COLUMNS = ["doc_id", "event", "text", "source_type", "unix_timestamp"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus.parquet"))
    args = parser.parse_args()

    df = pd.read_parquet(args.corpus)
    missing = [c for c in COLUMNS if c not in df]
    if missing:
        sys.exit(f"{args.corpus} is missing columns: {', '.join(missing)}")
    ratings = df.rating if "rating" in df else pd.Series([None] * len(df))

    from ragatouille import RAGPretrainedModel  # slow to import, so check the file first

    RAG = RAGPretrainedModel.from_pretrained("colbert-ir/colbertv2.0")
    path = RAG.index(
        index_name="crisis_facts_index",
        split_documents=False,  # CrisisFACTS text is already cut into sentences
        collection=df.text.tolist(),
        document_ids=df.doc_id.tolist(),
        document_metadatas=[
            {"event": r.event, "source": r.source_type, "timestamp": int(r.unix_timestamp),
             "rating": None if pd.isna(rating) else float(rating)}
            for r, rating in zip(df.itertuples(), ratings)
        ],
    )
    print(f"Index saved to {path}")


if __name__ == "__main__":
    main()
