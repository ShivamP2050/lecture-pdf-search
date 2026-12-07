# Retrieval evaluation

The reproducible benchmark uses 22 authored study questions and four original sample PDFs containing 14 labeled pages. Each query lists the expected source pages in `demo/queries.json`. Run `python evaluate.py` to reproduce the results.

| Ranker | Hit@1 | Hit@3 | MRR@10 |
|---|---:|---:|---:|
| BM25 | 90.9% (20/22) | 100% (22/22) | 0.955 |
| TF-IDF | 90.9% (20/22) | 100% (22/22) | 0.955 |

The evaluator ranks passages, takes the top ten, and keeps only the first occurrence of each source page. Hit@3 counts queries with a labeled page in the first three of those pages. MRR averages the reciprocal rank of the first labeled page, with zero for misses.

Both methods ranked the labeled page second for “difference between DFA and NFA” and “how to predict a yes or no outcome.” In the DFA case, two slides use the same acronyms. In the logistic regression case, the question uses everyday language and omits the technical terms that identify the target slide. The two methods tie on this benchmark. The collection is small and authored for this project, so these scores are a demonstration of the pipeline and cannot establish performance on unseen courses.

An earlier browser smoke test used two sample PDFs and two course PDFs. Both methods returned relevant first results on five queries and displayed the no-match state for a made-up term. The course PDFs are excluded from this package.
