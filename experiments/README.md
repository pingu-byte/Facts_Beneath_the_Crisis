# ColBERT or keyword search?

`compare_search.py` asks both searches the same 12 questions, three for each event, and logs one
MLflow run per search.

- **keyword** (BM25) scores a sentence by the words it shares with the question. Rare words count
  more.
- **colbert** turns every word into a vector and matches words with similar meanings, so
  "electricity" can match "power".

| In MLflow | What it means |
|---|---|
| `precision_at_5` | Of the top 5 results, the share a person judged to answer the question, averaged over the 12 questions |
| `median_ms` | The time a typical search takes, from 60 timed searches |
| `slowest_ms` | The slowest of those 60 searches |
| `per_question.json` | Precision for each question, to see where each search does well |
| `labels.csv` | Every judgment behind the scores |

**Why the results are judged by hand.** The data comes with NIST assessor ratings, but they say how
useful a fact was for summarizing a day, not whether it answers a given question. So `label` mixes
both searches' top 5 together and hides which search found each one.

**Limits.** It's 12 questions judged by one person, so a small difference may be chance. Speed
depends on the computer.

```bash
pip install -r experiments/requirements.txt
python experiments/compare_search.py label
python experiments/compare_search.py run
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5001
```
