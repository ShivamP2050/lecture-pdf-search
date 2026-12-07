"""Extract page-bounded passages and rank them with BM25 or TF-IDF."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from heapq import nlargest
from math import log, sqrt
from io import BytesIO
import re
import unicodedata

from pypdf import PdfReader
from pypdf.errors import PdfReadError


@dataclass(frozen=True)
class Passage:
    document: str
    page: int
    text: str


def tokenize(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"[^\W_]+", normalized)


def extract_pdf(document, data):
    passages = []
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("This PDF requires a password.")
        for number, page in enumerate(reader.pages, start=1):
            passages.extend(page_passages(document, number, page.extract_text()))
    except (PdfReadError, RecursionError) as error:
        raise ValueError("Could not read this PDF. Check that it opens in a PDF viewer.") from error

    if not passages:
        raise ValueError("No searchable text found. Scanned PDFs require OCR first.")
    return passages


def page_passages(document, page, text):
    text = re.sub(r"(?<=\w)-\r?\n(?=\w)", "", text)
    text = "".join(char for char in text if char.isprintable() or char.isspace())
    passages = []
    words = text.split()
    for start in range(0, len(words), 95):
        chunk = words[start:start + 120]
        if len(chunk) <= 25 and start > 0:
            break
        passage = " ".join(chunk)
        if tokenize(passage):
            passages.append(Passage(document, page, passage))
    return passages


class SearchIndex:
    def __init__(self, passages):
        self.passages = list(passages)
        self.postings = defaultdict(list)
        self.lengths = []
        counts = []
        for index, passage in enumerate(self.passages):
            tokens = tokenize(passage.text)
            self.lengths.append(len(tokens))
            frequency = Counter(tokens)
            counts.append(frequency)
            for term, count in frequency.items():
                self.postings[term].append((index, count))

        size = len(self.passages)
        self.average = sum(self.lengths) / max(1, size)
        self.bm25_idf = {}
        self.tfidf_idf = {}
        for term, matches in self.postings.items():
            df = len(matches)
            self.bm25_idf[term] = log(1 + (size - df + 0.5) / (df + 0.5))
            self.tfidf_idf[term] = log((size + 1) / (df + 1)) + 1

        self.norms = []
        for frequency in counts:
            squared = sum(
                ((1 + log(count)) * self.tfidf_idf[term]) ** 2
                for term, count in frequency.items()
            )
            self.norms.append(sqrt(squared))

    def search(self, query, method="bm25", limit=10):
        if method not in {"bm25", "tfidf"}:
            raise ValueError("Unknown ranking method.")
        scores = defaultdict(float)
        query_counts = Counter(tokenize(query))
        query_norm = sqrt(sum(
            ((1 + log(count)) * self.tfidf_idf.get(term, 1)) ** 2
            for term, count in query_counts.items()
        ))
        for term, weight in query_counts.items():
            for index, count in self.postings.get(term, ()):
                if method == "bm25":
                    k1 = 1.5
                    b = 0.75
                    length_factor = 1 - b + b * self.lengths[index] / self.average
                    score = self.bm25_idf[term] * count * (k1 + 1)
                    scores[index] += score / (count + k1 * length_factor)
                else:
                    idf = self.tfidf_idf[term]
                    score = (1 + log(weight)) * (1 + log(count)) * idf ** 2
                    scores[index] += score / (self.norms[index] * query_norm)

        results = nlargest(limit, scores, key=lambda index: (scores[index], -index))
        return [(self.passages[index], scores[index]) for index in results]
