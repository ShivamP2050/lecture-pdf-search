# Lecture PDF Search

A local search engine for finding passages across lecture slides, course notes, and other PDFs. Results show the passage, source filename, and one-based PDF page number. BM25 is the default, and TF-IDF cosine similarity is available for comparison.

## Run locally

Install Python 3.10 or newer. In a terminal in this folder, run:

```sh
python -m pip install -r requirements.txt
python app.py
```

On Windows, use `py` in place of `python` if that is how you start Python. The app requires no system PDF utilities.

Open <http://127.0.0.1:8000>, select one or more PDFs, and choose **Index PDFs**. For a quick demo, upload the PDFs in `demo/` and search for **convert NFA to DFA with epsilon closure**. Try selecting each ranking method. **Clear PDFs** resets the index.

The index lives in memory and is cleared when the server stops. Uploads are limited to 20 MB per file. Uploading a file with the same name replaces the previous entry. Image-only scans need OCR before indexing. The local server is intended for one user.

## Implementation

- See [Implementation details](docs/IMPLEMENTATION.md) for the PDF processing pipeline, inverted index, ranking formulas, and evaluation design.
- `search.py` uses pypdf to extract PDF text and preserves physical page boundaries. It creates passages of up to 120 whitespace-delimited words with 25 words of overlap. Tokenization case-folds and normalizes Unicode, then keeps alphanumeric tokens.
- `SearchIndex` stores an inverted index of term frequencies. BM25 uses k1 = 1.5 and b = 0.75. The TF-IDF baseline uses logarithmic term frequency, smoothed inverse document frequency, and cosine similarity. The interface returns up to ten matching passages.
- `app.py` serves the local HTTP endpoints and keeps the shared in-memory index. `index.html` provides PDF upload, ranking selection, and passage browsing without a frontend build step.

## Evaluate search quality

`evaluate.py` compares how well BM25 and TF-IDF rank relevant PDF pages. It uses the same search code as the web app and runs independently of `app.py`.

### Run the evaluation

From the project folder, run `python evaluate.py`. The script indexes the four sample PDFs in `demo/` and runs the 22 study questions in `demo/queries.json` using both ranking methods. Each question has one or more labeled relevant pages, identified by filename and PDF page number.

For each query, the script retrieves up to ten passages. If multiple passages come from the same PDF page, it keeps the highest-ranked one for evaluation. It then records the rank of the first labeled page. Page numbers start at 1.

### Worked example

Consider the query `convert NFA to DFA with epsilon closure`. The labeled page is `automata.pdf`, page 2, which explains subset construction. Both methods returned that page first, so the query counted as a hit for both Hit@1 and Hit@3 and earned a reciprocal rank of `1`.

A harder query was `difference between DFA and NFA`. Both methods placed the labeled page, `automata.pdf`, page 1, second. The subset construction page also uses both acronyms, so it shares important terms with the query even though page 1 answers the comparison more directly. This query counted toward Hit@3 and earned a reciprocal rank of `1/2`.

### Metrics and results

| Metric | What it measures | BM25 | TF-IDF |
| --- | --- | ---: | ---: |
| Hit@1 | Fraction of queries with a labeled page ranked first | 90.9% (20/22) | 90.9% (20/22) |
| Hit@3 | Fraction of queries with a labeled page among the first three distinct pages | 100% (22/22) | 100% (22/22) |
| MRR@10 | Mean reciprocal rank of the first labeled page among the top ten retrieved passages after deduplicating by page | 0.955 | 0.955 |

For MRR, a first-place match earns `1`, a second-place match earns `1/2`, and a query with no labeled page in the retrieved results earns `0`. In this benchmark, both methods ranked the labeled page first for 20 queries and second for the other two. The mean was `(20 × 1 + 2 × 0.5) / 22 = 0.955` after rounding.

Both methods tied on this benchmark. These metrics track the position of the first labeled page, so the scores can match even when the two methods order other passages differently. The benchmark uses a small set of original sample PDFs, so its scores describe performance on this collection.

### Evaluate your own PDFs

Put the PDFs you want to evaluate in a folder and create a JSON file of study queries. Label the relevant pages before running the evaluation so the expected results are independent of either ranking method. A query can have more than one relevant page.

```json
[
  {
    "query": "convert NFA to DFA with epsilon closure",
    "relevant": [["automata.pdf", 2]]
  }
]
```

Use the exact PDF filenames in the labels. Then run:

```sh
python evaluate.py --pdf-dir path/to/pdfs --queries path/to/queries.json
```
