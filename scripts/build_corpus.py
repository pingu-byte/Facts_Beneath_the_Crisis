"""Build data/corpus.parquet from the public CrisisFACTS utilities repository.

    git clone https://github.com/crisisfacts/utilities
    python scripts/build_corpus.py path/to/utilities

Two kinds of record come out:

post  An original Reddit, X/Twitter or news sentence with its stream ID and time. The
      public repository only has these for Hurricane Florence.
fact  A one-sentence statement that a 2023 track participant's system extracted for one
      event and day. Some were written by language models. The platform it came from is
      not recorded. Where NIST assessors rated the statement, `rating` holds the score.
"""
import argparse
import gzip
import html
import json
import re
from pathlib import Path

import pandas as pd

EVENTS = ["CrisisFACTS-004", "CrisisFACTS-009", "CrisisFACTS-012", "CrisisFACTS-015"]
EVAL = "03-Evaluation"


def clean(text):
    text = html.unescape(html.unescape(text))
    text = re.sub(r"\[([^\]]+)\]\(https?://[^)]*\)?", r"\1", text)  # markdown links
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_`>#]{2,}|^\s*[>*•\-]+\s*", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def worth_keeping(text):
    return len(re.findall(r"[A-Za-z]{2,}", text)) >= 4


def florence_posts(root):
    path = root / EVAL / "2022/01-AutoEvaluation/submissions.extractive/baseline.run1.json.gz"
    seen = {}
    with gzip.open(path, "rt", encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            if row["streamID"].startswith("CrisisFACTS-004"):
                seen[row["streamID"]] = row
    for doc_id, row in seen.items():
        yield {
            "doc_id": doc_id,
            "event": "CrisisFACTS-004",
            "text": clean(row["factText"]),
            "source_type": doc_id.split("-")[2],
            "unix_timestamp": int(row["unixTimestamp"]),
            "rating": None,
        }


def extracted_facts(root):
    base = root / EVAL / "2023"
    dates = json.loads((base / "00-createSummaries/event_data.json").read_text())
    for path in sorted((base / "00-createSummaries/collapsed-event-days").glob("*.json")):
        request = path.stem.removeprefix("Collapsed-")
        event = request.rsplit("-", 1)[0]
        if event not in EVENTS:
            continue
        day = pd.Timestamp(dates[request].rsplit(", ", 1)[1], tz="UTC")
        labels = base / "02-scoreSubmissions/daily.fact.labels" / f"{request}.json"
        ratings = {}
        if labels.exists():
            for line in labels.read_text().splitlines():
                row = json.loads(line)
                if row["assessor_score"]:  # 0 means no assessor labelled it
                    ratings[row["collapsed_fact_id"]] = float(row["assessor_score"])
        for row in json.loads(path.read_text()):
            yield {
                "doc_id": row["collapsed_fact_id"],
                "event": event,
                "text": clean(row["fact_text"]),
                "source_type": "Extracted fact",
                "unix_timestamp": int(day.timestamp()),
                "rating": ratings.get(row["collapsed_fact_id"]),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("utilities", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data/corpus.parquet"))
    args = parser.parse_args()

    df = pd.DataFrame([*florence_posts(args.utilities), *extracted_facts(args.utilities)])
    df = df[df.text.map(worth_keeping)]
    df = df.assign(key=df.text.str.lower()).drop_duplicates(["event", "key"]).drop(columns="key")
    df = df.reset_index(drop=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.out, index=False)
    print(df.groupby(["event", "source_type"]).size().to_string())
    print(f"{len(df):,} records -> {args.out}")


if __name__ == "__main__":
    main()
