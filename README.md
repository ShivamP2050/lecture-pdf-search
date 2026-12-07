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

- `search.py` uses pypdf to extract PDF text and preserves physical page boundaries. It creates passages of up to 120 whitespace-delimited words with 25 words of overlap. Tokenization case-folds and normalizes Unicode, then keeps alphanumeric tokens.
- `SearchIndex` stores an inverted index of term frequencies. BM25 uses k1 = 1.5 and b = 0.75. The TF-IDF baseline uses logarithmic term frequency, smoothed inverse document frequency, and cosine similarity. The interface returns up to ten matching passages.
- `app.py` serves the local HTTP endpoints and keeps the shared in-memory index. `index.html` provides PDF upload, ranking selection, and passage browsing without a frontend build step.

## Evaluate

```sh
python evaluate.py
python evaluate.py --pdf-dir path/to/pdfs --queries path/to/queries.json
```

The included query set is labeled against four original sample PDFs. A query entry has the form `{"query": "what is an inverted index?", "relevant": [["retrieval.pdf", 1]]}`. For each ranking method, the script takes the first ten passages, deduplicates them by source page in rank order, and reports Hit@1, Hit@3, and MRR@10. A missed query contributes zero to MRR.

The demo measures whether the pipeline works on a small controlled collection. See [Evaluation results](EVALUATION.md) for the measured results and limitations.
