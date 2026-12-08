# Lecture PDF Search implementation

Lecture PDF Search retrieves passages across uploaded lecture notes and identifies each passage by PDF filename and page number. It uses one inverted index for two ranking methods, BM25 and TF-IDF cosine similarity. For installation and usage, see the [README](../README.md).

## Architecture

| File | What it does |
| --- | --- |
| [`index.html`](../index.html) | Provides the upload form, search box, ranking selector, and results. JavaScript sends requests to the Python server and renders its responses. |
| [`app.py`](../app.py) | Serves the interface and JSON endpoints, manages the uploaded document collection, and rebuilds the index when the collection changes. |
| [`search.py`](../search.py) | Extracts PDF text, creates passages, builds the inverted index, and ranks matching passages. |
| [`evaluate.py`](../evaluate.py) | Runs both rankers on labeled queries using the same extraction and ranking code as the web app. |

## From PDF upload to searchable passages

1. The browser sends each selected file to `POST /upload?name=...` as PDF bytes. The server checks the filename extension and accepts files up to 20 MiB.
2. `extract_pdf` reads the bytes using `pypdf` and extracts text one physical PDF page at a time. It numbers pages starting at 1, including pages without extractable text, so a result points to the same position in a PDF viewer.
3. `page_passages` rejoins words split by a hyphen and line break, removes nonprintable characters except whitespace, and splits the text into chunks of up to 120 words with a stride of 95. Adjacent chunks overlap by 25 words. For example, a 200-word page produces passages containing words 1–120 and 96–200. The overlap keeps some context around a chunk boundary. Passages never cross page boundaries, and a trailing chunk that would only repeat the previous chunk's overlap is skipped.
4. Each passage stores its filename, page number, and cleaned text. After successful extraction, the server rebuilds the index from all current passages. Reusing a filename replaces the document with that name. An upload that returns an extraction error leaves the previously indexed collection available.

## Inverted index

`SearchIndex` applies the same tokenizer to passages and queries. It normalizes Unicode with NFKC, case-folds text, and extracts runs of letters and numbers. For example, `DFA vs. NFA` becomes `dfa`, `vs`, and `nfa`.

The index maps each term to a postings list of `(passage ID, term frequency)` pairs. For example, the posting `(4, 2)` for `epsilon` means that term appears twice in passage 4. The index also stores passage lengths, average passage length, term IDF values for both rankers, and TF-IDF passage vector norms. Here, **document frequency** means the number of indexed *passages* that contain a term. One PDF can contribute many passages.

At search time the ranker only visits the postings lists for query terms. It accumulates scores for passages that share at least one term with the query and selects up to ten results. Higher scores come first. Ties favor the earlier passage in the index.

## Ranking methods

### BM25

BM25 adds one score contribution for each distinct query term found in a passage. For a term with frequency `f` in a passage of length `L`, the contribution is:

```text
idf = ln(1 + (N - df + 0.5) / (df + 0.5))
length_factor = 1 - b + b × L / average_passage_length
contribution = idf × f × (k1 + 1) / (f + k1 × length_factor)
```

`N` is the number of passages and `df` is the number containing the term. The code uses `k1 = 1.5` and `b = 0.75`. A rare term such as `epsilon` can contribute more than a common term. Repeating the term increases its score by progressively smaller amounts, and the length adjustment reduces the advantage of longer passages.

### TF-IDF cosine similarity

TF-IDF represents each passage and query as a weighted term vector. For a term with positive frequency in a vector, the weight is:

```text
idf = ln((N + 1) / (df + 1)) + 1
weight = (1 + ln(term_frequency)) × idf
cosine_similarity = dot(query_vector, passage_vector) / (query_norm × passage_norm)
```

The dot product uses the terms shared by the query and passage. The passage norm includes every term in the passage, so unrelated terms can reduce the similarity even though they contribute nothing to the dot product. Both rankers use the same tokens and candidate passages, so they can agree on the first result while ordering lower results differently.

## Request and result flow

| Endpoint | Behavior |
| --- | --- |
| `GET /` | Serves the HTML and JavaScript interface. |
| `GET /library` | Returns the filenames currently indexed. |
| `POST /upload?name=...` | Extracts and indexes one PDF, then returns the filename list and the new PDF's passage count. |
| `GET /search?q=...&method=bm25` | Returns ranked results with `document`, `page`, `text`, and `score`. Use `tfidf` for the other ranker. |
| `POST /clear` | Removes the current collection and resets the index. |

For example, after indexing the sample PDFs, `convert NFA to DFA with epsilon closure` retrieves the subset construction passage in `automata.pdf`, page 2. The browser displays the passage and its source. It displays a no-match message if the server returns an empty list.

The server binds to `127.0.0.1:8000` and keeps the collection and index in memory. A lock protects updates. Each search takes a reference to the current index before scoring, so it uses one consistent snapshot while another request can replace the index. Stopping the server clears the collection. Rebuilding the full index keeps collection-wide statistics consistent and is suited to a small set of course PDFs.

## Evaluation and limitations

The [evaluation results](../EVALUATION.md) describe the 22-query benchmark. The web interface ranks individual passages. The evaluator takes the top ten passages, keeps the first occurrence of each source page, and scores the rank of the first labeled relevant page.

Both rankers require shared tokens. A paraphrased query can miss the intended page if the PDF uses different terminology. The tokenizer keeps common words, so a passage can also appear lower in the list because it shares generic words with a question. Extraction depends on the PDF's text layer. Image-only scans need OCR first, and layouts such as multi-column slides can affect the extracted reading order.
