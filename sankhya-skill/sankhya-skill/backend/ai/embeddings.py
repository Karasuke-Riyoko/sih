"""
Semantic index over the competency framework and the learning catalogue.

Design decision
---------------
The platform must run offline, on any machine, with no model download and no API key -
a hard requirement for a government deployment and for a live demo. So the default
semantic backend is a classical *latent semantic* model built with scikit-learn:

    TF-IDF (word 1-2 grams, sublinear tf)  ->  TruncatedSVD (LSA)  ->  L2 normalise

This is a genuine distributional semantic space: it places "machine learning",
"artificial intelligence" and "predictive model" near each other because they co-occur
across the corpus, so free-text like "worked on automating IIP validation with python
scripts" matches TEC-PYTHON and STA-DATA-QUALITY without any keyword being identical.

If `sentence-transformers` happens to be installed, the index transparently upgrades to
transformer embeddings - the public API of this module does not change. That is the only
difference between DEMO and a production deployment with a GPU.
"""

from __future__ import annotations

import re
import threading

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from ..data.competencies import COMPETENCIES, competency_text
from ..data.courses import COURSES, course_text
from ..data.roles import ROLES

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "has",
    "have", "had", "not", "but", "its", "it", "as", "at", "by", "of", "in", "on", "to",
    "a", "an", "is", "be", "or", "which", "their", "they", "we", "our", "can", "will",
    "shall", "may", "such", "also", "into", "under", "over", "than", "then", "these",
    "those", "there", "here", "how", "what", "when", "where", "who", "whom", "been",
}


def normalise_text(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9\s\-/+]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


class SemanticIndex:
    """Shared vector space for competencies, courses and arbitrary free text."""

    def __init__(self, n_components: int = 96):
        self.n_components = n_components
        self._lock = threading.Lock()
        self.backend = "tfidf-svd"
        self._st_model = None

        self.competency_ids = [c["id"] for c in COMPETENCIES]
        self.course_ids = [c["id"] for c in COURSES]

        comp_docs = [competency_text(c) for c in COMPETENCIES]
        course_docs = [course_text(c) for c in COURSES]
        role_docs = [f"{r['name']}. {r['description']}" for r in ROLES]
        corpus = comp_docs + course_docs + role_docs

        self._try_sentence_transformers()

        if self._st_model is not None:
            self.backend = "sentence-transformers"
            mat = self._st_encode(corpus)
        else:
            self.vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True,
                min_df=1,
                max_df=0.85,
                stop_words=sorted(_STOPWORDS),
                preprocessor=normalise_text,
            )
            tfidf = self.vectorizer.fit_transform(corpus)
            n_comp = min(self.n_components, min(tfidf.shape) - 1)
            self.svd = TruncatedSVD(n_components=max(n_comp, 2), random_state=42)
            mat = self.svd.fit_transform(tfidf)
            mat = self._l2(mat)

        n_c, n_k = len(comp_docs), len(course_docs)
        self.competency_vectors = mat[:n_c]
        self.course_vectors = mat[n_c:n_c + n_k]
        self.role_vectors = mat[n_c + n_k:]

        self._comp_pos = {cid: i for i, cid in enumerate(self.competency_ids)}
        self._course_pos = {cid: i for i, cid in enumerate(self.course_ids)}

    # ------------------------------------------------------------------ backends
    def _try_sentence_transformers(self):
        try:  # pragma: no cover - only exercised where the package exists
            from sentence_transformers import SentenceTransformer
            self._st_model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:
            self._st_model = None

    def _st_encode(self, docs):  # pragma: no cover
        vecs = self._st_model.encode(list(docs), show_progress_bar=False)
        return self._l2(np.asarray(vecs, dtype=float))

    @staticmethod
    def _l2(mat):
        mat = np.asarray(mat, dtype=float)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return mat / norms

    # ------------------------------------------------------------------- encoding
    def encode(self, texts):
        """Encode arbitrary text into the same space. Returns (n, d) float array."""
        single = isinstance(texts, str)
        docs = [texts] if single else list(texts)
        if not docs:
            return np.zeros((0, self.competency_vectors.shape[1]))
        with self._lock:
            if self._st_model is not None:  # pragma: no cover
                mat = self._st_encode(docs)
            else:
                mat = self._l2(self.svd.transform(self.vectorizer.transform(docs)))
        return mat[0] if single else mat

    # ------------------------------------------------------------------ retrieval
    def competency_scores(self, text):
        """Cosine similarity of free text against every competency. -> {comp_id: score}"""
        v = self.encode(text)
        sims = self.competency_vectors @ v
        return {cid: float(sims[i]) for cid, i in self._comp_pos.items()}

    def course_scores(self, text):
        v = self.encode(text)
        sims = self.course_vectors @ v
        return {cid: float(sims[i]) for cid, i in self._course_pos.items()}

    def courses_for_competency(self, competency_id, top_k=10):
        """Semantic neighbours of a competency among courses (complements exact mapping)."""
        i = self._comp_pos.get(competency_id)
        if i is None:
            return []
        sims = self.course_vectors @ self.competency_vectors[i]
        order = np.argsort(-sims)[:top_k]
        return [(self.course_ids[j], float(sims[j])) for j in order]

    def similar_competencies(self, competency_id, top_k=5):
        i = self._comp_pos.get(competency_id)
        if i is None:
            return []
        sims = self.competency_vectors @ self.competency_vectors[i]
        sims[i] = -1
        order = np.argsort(-sims)[:top_k]
        return [(self.competency_ids[j], float(sims[j])) for j in order]

    def search_courses(self, query, top_k=10):
        scores = self.course_scores(query)
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:top_k]
        return ranked


_INDEX = None
_INDEX_LOCK = threading.Lock()


def get_index() -> SemanticIndex:
    """Process-wide singleton; built once on first use (~0.3 s)."""
    global _INDEX
    if _INDEX is None:
        with _INDEX_LOCK:
            if _INDEX is None:
                _INDEX = SemanticIndex()
    return _INDEX
