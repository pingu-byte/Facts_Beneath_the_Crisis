# Facts Beneath the Crisis

A search engine for what people said during four disasters: Hurricane Florence (2018), the
Beirut explosion (2020), the Tennessee derecho (2020) and the Kincade Fire (2019). Type a
question and it ranks the posts, news sentences and extracted facts that best answer it.

This is a rebuild of a DSAN 6700 final project by Hannah Kim, Nolan Penoyer, Eric Dapkus,
Kendall Gilbert and Corwin Dark. Like the original, it runs ColBERT through RAGatouille behind a
Flask server. The page is React.

## Run it

You need Python 3.12 and a C++ compiler. On a Mac, `xcode-select --install` provides the
compiler. RAGatouille's libraries don't work with the newest Python and transformers releases, so
`requirements.txt` pins the versions from the team's notebook.

```bash
conda create -n crisis python=3.12
conda activate crisis
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5007. The first start downloads the ColBERT model (about 440 MB) and
the first search compiles RAGatouille's search code, so give it a few minutes. After that,
searches take a fraction of a second.

This was built and tested on Linux, not on a Mac. If a Mac stops with "OMP: Error #15", start it with
`KMP_DUPLICATE_LIB_OK=TRUE python app.py`.

The page is already built, so you only need Node to change it:

```bash
cd frontend
npm install
npm run dev      # live editing, with app.py running in another terminal
npm run build    # updates the page app.py serves
```

Tests: `python -m pytest`

## The data

The team's index covered roughly 900,000 sentences, but the copy in the project folder held only
Git LFS pointers (130-byte placeholders), so it can't be searched. This version uses what the
CrisisFACTS organizers publish at https://github.com/crisisfacts/utilities under the MIT license:

| Event | Posts and news | Extracted facts |
|---|---|---|
| Hurricane Florence | 43,229 | 1,527 |
| Beirut Explosion | 0 | 1,486 |
| Tennessee Derecho | 0 | 1,237 |
| Kincade Fire | 0 | 1,690 |

- **Posts and news** are original sentences from Reddit, Twitter and news sites. There is no
  Facebook text.
- **Extracted facts** were pulled from the full dataset by 2023 track participants' systems.
  Some were written by language models, and they can be wrong. The platform isn't recorded.
  Where NIST assessors rated one, the app shows the rating.

### Use the full dataset

If you get the full data back (for example `raw_data.parquet` from `Nolan_Rag.ipynb`), rebuild
the index from it. The columns it needs are `doc_id`, `event`, `text`, `source_type` and
`unix_timestamp`.

```bash
python scripts/build_index.py --corpus raw_data.parquet
```

The original took about 48 hours for 900,000 sentences. The smaller corpus takes an hour or two.

To rebuild the smaller corpus: `python scripts/build_corpus.py path/to/utilities`, then
`python scripts/build_index.py`.

## What changed from the original

- **Source filters work properly.** The original took the top results first and filtered them
  afterwards, so asking for 10 News results could return none. The app now passes the filter to
  RAGatouille, which ranks only the matching records.
- **You can choose an event**, and see which days the answers came from.
- **"Tennessee Flooding" is now "Tennessee Derecho".** The data is event CrisisFACTS-012, a
  windstorm. The Tennessee floods are a different event (011).
- **The suggested questions** come from `queries/event_queries.parquet`, with typos fixed.

## Files

```
app.py                     Flask server
.ragatouille/              the search index (a hidden folder)
backend/search.py          RAGatouille search, filters and page data
scripts/build_corpus.py    public CrisisFACTS files -> data/corpus.parquet
scripts/build_index.py     RAGatouille indexing
scripts/export_preview.py  data files for the serverless preview
frontend/                  React page
tests/                     API and ranking tests
```

## Run it with Docker

With Docker Desktop running:

```bash
docker compose up --build
```

Then open http://localhost:5007. The first build downloads PyTorch and the ColBERT model and
compiles the search code, so it takes a while. The container starts ready to search.

## Tests and deployment

`.github/workflows/deploy.yml` runs on GitHub Actions for every push to `main` and every pull
request. It builds the Docker image, runs the tests inside it, starts the app and makes a real
search. If all of that passes on `main`, it updates the GitHub Pages site. In the repo's
Settings > Pages, the source must be set to "GitHub Actions".

GitHub Pages can't run Python, so the online site shows ColBERT results saved by
`scripts/export_preview.py` for the listed questions and a keyword search for anything else.
