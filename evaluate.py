"""Measure page-level Hit@1, Hit@3, and MRR@10 for both rankers."""

import argparse
import json
from pathlib import Path

from search import SearchIndex, extract_pdf


def evaluate(index, queries, method):
    ranks = []
    for example in queries:
        relevant = {tuple(page) for page in example["relevant"]}
        results = index.search(example["query"], method, limit=10)
        pages = dict.fromkeys((passage.document, passage.page) for passage, _ in results)
        rank = None
        for position, page in enumerate(pages, start=1):
            if page in relevant:
                rank = position
                break
        ranks.append(rank)
        print(f"  {example['query']} | first relevant page: {rank or 'miss'}")

    count = len(ranks)
    hit1 = sum(rank == 1 for rank in ranks) / count
    hit3 = sum(rank is not None and rank <= 3 for rank in ranks) / count
    mrr = sum(1 / rank for rank in ranks if rank is not None) / count
    print(f"  Hit@1 {hit1:.1%} | Hit@3 {hit3:.1%} | MRR@10 {mrr:.3f}")


def main():
    demo = Path(__file__).with_name("demo")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", type=Path, default=demo)
    parser.add_argument("--queries", type=Path, default=demo / "queries.json")
    args = parser.parse_args()
    files = sorted(args.pdf_dir.glob("*.pdf"))
    if not files:
        parser.error("The PDF directory must contain at least one .pdf file.")
    queries = json.loads(args.queries.read_text(encoding="utf-8"))
    if not queries:
        parser.error("The query file must contain at least one labeled query.")

    passages = []
    for path in files:
        passages.extend(extract_pdf(path.name, path.read_bytes()))
    index = SearchIndex(passages)
    for method in ("bm25", "tfidf"):
        print(method.upper())
        evaluate(index, queries, method)


if __name__ == "__main__":
    main()
