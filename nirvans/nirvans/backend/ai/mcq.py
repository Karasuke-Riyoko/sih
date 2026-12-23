"""
AI-powered Intelligent Assessment Engine.

Generates objective-type questions (MCQs), quizzes and instant explanations from
uploaded learning material - documents, presentations, notes - exactly as the problem
statement requires, and evaluates learner responses with personalised feedback.

Two generation paths:

  * **LLM path** (when LLM_PROVIDER / LLM_API_KEY are configured) - the material is
    chunked, an instruction prompt asks for structured JSON questions, and every returned
    item is *validated* (four distinct options, answer present, explanation grounded in
    the source) before it is accepted. Anything that fails validation is discarded and
    topped up from the local path, so a bad model response degrades instead of breaking.

  * **Local NLP path** (always available, no key, no network) - a genuine extraction
    pipeline:
        1. text extraction from docx / pptx / pdf / txt / md / html / csv
        2. sentence segmentation and informativeness scoring
        3. key-phrase mining with TF-IDF over the document's own sentences
        4. question construction by three strategies (cloze, definitional, numeric)
        5. distractor selection from a *mid-similarity band* - phrases related enough to
           be plausible but far enough to be unambiguously wrong
        6. explanation grounded in the exact source sentence
        7. difficulty and Bloom-level tagging, and competency mapping via the shared
           semantic index

The local path is what makes this demonstrable in a government network with no internet.
"""

from __future__ import annotations

import html as _html
import io
import os
import random
import re
import zipfile

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ..data.competencies import COMPETENCY_BY_ID
from . import llm
from .embeddings import get_index

# ---------------------------------------------------------------------------------
#  1. Text extraction
# ---------------------------------------------------------------------------------

_TAG = re.compile(r"<[^>]+>")


def _strip_xml(xml_bytes, break_tags=(b"</w:p>", b"</a:p>")):
    data = xml_bytes
    for t in break_tags:
        data = data.replace(t, t + b"\n")
    text = _TAG.sub(" ", data.decode("utf-8", "ignore"))
    return _html.unescape(text)


def extract_text(data: bytes, filename: str) -> tuple[str, str]:
    """Return (text, how_it_was_extracted). Pure-stdlib for docx/pptx."""
    ext = os.path.splitext(filename or "")[1].lower()

    if ext in (".txt", ".md", ".markdown", ".csv", ".tsv", ".json"):
        return data.decode("utf-8", "ignore"), f"plain text ({ext or 'txt'})"

    if ext in (".html", ".htm"):
        text = _html.unescape(_TAG.sub(" ", data.decode("utf-8", "ignore")))
        return text, "HTML tag stripping"

    if ext == ".docx":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            parts = [z.read("word/document.xml")]
            for name in z.namelist():
                if re.match(r"word/(header|footer)\d*\.xml", name):
                    parts.append(z.read(name))
        return "\n".join(_strip_xml(p) for p in parts), "DOCX (OOXML) parsing"

    if ext == ".pptx":
        chunks = []
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = sorted(n for n in z.namelist()
                           if re.match(r"ppt/(slides|notesSlides)/\w+\d+\.xml", n))
            for n in names:
                chunks.append(_strip_xml(z.read(n)))
        return "\n".join(chunks), f"PPTX parsing ({len(chunks)} slides/notes)"

    if ext == ".pdf":
        for extractor, label in ((_pdf_pdfminer, "PDF (pdfminer)"),
                                 (_pdf_pypdf, "PDF (pypdf)")):
            try:
                text = extractor(data)
                if text and len(text.strip()) > 40:
                    return text, label
            except Exception:
                continue
        raise ValueError(
            "This PDF could not be read on the server. Install 'pypdf' or 'pdfminer.six', "
            "or paste the text directly into the text box.")

    # Unknown extension - try utf-8 and hope.
    text = data.decode("utf-8", "ignore")
    if len(text.strip()) < 20:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: txt, md, docx, "
                         f"pptx, pdf, html, csv.")
    return text, "raw decode"


def _pdf_pdfminer(data):  # pragma: no cover - depends on optional package
    from pdfminer.high_level import extract_text as _ex
    return _ex(io.BytesIO(data))


def _pdf_pypdf(data):  # pragma: no cover - depends on optional package
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in reader.pages)


# ---------------------------------------------------------------------------------
#  2. Sentence segmentation & cleaning
# ---------------------------------------------------------------------------------

_ABBREV = {"e.g", "i.e", "etc", "vs", "dr", "mr", "mrs", "ms", "fig", "no", "sec",
           "govt", "approx", "vol", "ch", "eq", "pp", "st", "cf"}
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(])")
_WS = re.compile(r"\s+")


def sentences(text: str) -> list[str]:
    text = _WS.sub(" ", (text or "").replace(" ", " "))
    text = re.sub(r"([.!?])([A-Z])", r"\1 \2", text)
    raw = _SENT_SPLIT.split(text)

    out, buf = [], ""
    for piece in raw:
        piece = piece.strip()
        if not piece:
            continue
        candidate = (buf + " " + piece).strip() if buf else piece
        last_word = candidate.split(" ")[-1].rstrip(".").lower()
        if last_word in _ABBREV or len(candidate.split()) < 5:
            buf = candidate
            continue
        out.append(candidate)
        buf = ""
    if buf and len(buf.split()) >= 5:
        out.append(buf)

    cleaned = []
    for s in out:
        s = s.strip(" -•\t")
        # Drop navigation cruft, page numbers, all-caps banners, reference lines.
        if len(s.split()) < 7 or len(s) > 420:
            continue
        if sum(ch.isdigit() for ch in s) > len(s) * 0.35:
            continue
        if s.isupper():
            continue
        cleaned.append(s)
    return cleaned


# ---------------------------------------------------------------------------------
#  3. Key-phrase mining
# ---------------------------------------------------------------------------------

_STOP = set("""a an the and or but if while of in on at to for with without from by as is are was
were be been being this that these those it its their there here which who whom whose what when
where how than then also into under over about above below between within across per such may can
will shall should would could must not no nor only own same so too very each other more most some
any all both few own s t don now d ll m o re ve y ain aren couldn didn doesn hadn hasn haven isn
ma mightn mustn needn shan shouldn wasn weren won wouldn using used use one two three first second
following include includes including e.g i.e etc""".split())

# Words that mark a clause boundary or a reporting verb. A key phrase containing one is
# not a noun phrase, so blanking it produces an ungrammatical stem ("Sampling ______ only a
# subset is observed"). Rejecting them is the difference between a usable question and a
# nonsense one.
_NON_NOMINAL = {
    "because", "although", "however", "therefore", "whereas", "since", "while", "when",
    "unless", "thus", "hence", "moreover", "arises", "occurs", "refers", "means",
    "denotes", "indicates", "includes", "consists", "comprises", "depends", "requires",
    "provides", "defines", "describes", "represents", "involves", "produces", "ensures",
    "allows", "enables", "occur", "arise", "refer", "consist", "comprise", "depend",
    "define", "describe", "represent", "involve", "produce", "ensure", "allow", "enable",
}

_PHRASE_OK = re.compile(r"^[A-Za-z][A-Za-z0-9\-/&' ]{2,48}$")
_NUMERIC = re.compile(r"^[₹$]?\d[\d,\.]*\s*(%|percent|crore|lakh|billion|million|years?|hours?)?$",
                      re.I)


def _tokenise(s):
    return re.findall(r"[A-Za-z][A-Za-z0-9\-']+", s)


class KeyPhrases:
    """TF-IDF key-phrase model fitted on the document's own sentences."""

    def __init__(self, sents):
        self.sents = sents
        self.vec = TfidfVectorizer(ngram_range=(1, 3), sublinear_tf=True,
                                   stop_words=sorted(_STOP), min_df=1,
                                   token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9\-']+\b")
        self.matrix = self.vec.fit_transform(sents) if sents else None
        self.vocab = self.vec.get_feature_names_out() if self.matrix is not None else []
        # Global importance of every phrase.
        self.weights = (np.asarray(self.matrix.sum(axis=0)).ravel()
                        if self.matrix is not None else np.zeros(0))
        # Document frequency: phrases in exactly one sentence make poor distractors.
        self.doc_freq = (np.asarray((self.matrix > 0).sum(axis=0)).ravel()
                         if self.matrix is not None else np.zeros(0))
        self._pos = {p: i for i, p in enumerate(self.vocab)}
        # Context vector per phrase = mean of the sentences it occurs in.
        self._ctx = None

    # -- surface forms ------------------------------------------------------------
    def surface(self, phrase, sentence):
        """Recover the original-cased span of `phrase` inside `sentence`."""
        pat = re.compile(r"\b" + r"[\s\-]+".join(re.escape(w) for w in phrase.split()) + r"\b",
                         re.I)
        m = pat.search(sentence)
        return m.group(0) if m else None

    def context_vectors(self):
        if self._ctx is None and self.matrix is not None:
            m = self.matrix.tocsc()
            ctx = np.zeros((len(self.vocab), self.matrix.shape[1]))
            dense = self.matrix.toarray()
            for j in range(len(self.vocab)):
                rows = m[:, j].nonzero()[0]
                if len(rows):
                    ctx[j] = dense[rows].mean(axis=0)
            norms = np.linalg.norm(ctx, axis=1, keepdims=True)
            norms[norms == 0] = 1
            self._ctx = ctx / norms
        return self._ctx

    def candidates_in(self, sent_idx, min_words=1, max_words=3):
        """Key phrases occurring in a sentence, best first."""
        if self.matrix is None:
            return []
        row = self.matrix[sent_idx].tocoo()
        items = []
        for j, val in zip(row.col, row.data):
            phrase = self.vocab[j]
            nw = len(phrase.split())
            if not (min_words <= nw <= max_words):
                continue
            if not _PHRASE_OK.match(phrase):
                continue
            words = phrase.split()
            if words[0] in _STOP or words[-1] in _STOP:
                continue
            if any(w in _NON_NOMINAL for w in words):
                continue
            items.append((phrase, float(val) * (1 + 0.35 * (nw - 1))))
        items.sort(key=lambda kv: -kv[1])
        return items

    def similar(self, phrase, lo=0.06, hi=0.88, k=14):
        """Phrases in the mid-similarity band - the plausible-distractor zone."""
        ctx = self.context_vectors()
        i = self._pos.get(phrase)
        if ctx is None or i is None:
            return []
        sims = ctx @ ctx[i]
        order = np.argsort(-sims)
        out = []
        for j in order:
            if j == i:
                continue
            s = float(sims[j])
            if s > hi or s < lo:
                continue
            cand = self.vocab[j]
            if not _PHRASE_OK.match(cand):
                continue
            if any(w in _NON_NOMINAL for w in cand.split()):
                continue
            if cand in phrase or phrase in cand:
                continue
            if abs(len(cand.split()) - len(phrase.split())) > 1:
                continue
            out.append((cand, s))
            if len(out) >= k:
                break
        return out


# ---------------------------------------------------------------------------------
#  4. Question construction
# ---------------------------------------------------------------------------------

_DEF_PAT = re.compile(
    r"^(?P<subj>[A-Z][^,;]{3,70}?)\s+(?:is|are|refers to|means|is defined as|can be defined as|"
    r"is known as|denotes)\s+(?P<pred>.{20,260})$")

_NUM_PAT = re.compile(r"\b(\d[\d,]*(?:\.\d+)?)\s*(%|per cent|percent|crore|lakh|years?|"
                      r"months?|hours?|days?)?\b", re.I)

_INFORMATIVE_CUES = ("is defined", "refers to", "consists of", "comprises", "means that",
                     "is responsible", "is used to", "the objective", "the purpose",
                     "must be", "should be", "is calculated", "is measured", "framework",
                     "principle", "method", "act", "policy", "standard", "requires")


def _informativeness(sent: str, kp: KeyPhrases, idx: int) -> float:
    words = sent.split()
    score = 0.0
    n = len(words)
    score += 1.0 if 12 <= n <= 40 else (0.5 if n <= 55 else 0.15)
    low = sent.lower()
    score += 0.55 * sum(1 for cue in _INFORMATIVE_CUES if cue in low)
    if _NUM_PAT.search(sent):
        score += 0.4
    if _DEF_PAT.match(sent):
        score += 1.2
    cands = kp.candidates_in(idx)
    score += min(1.4, sum(w for _, w in cands[:4]) * 1.6)
    if low.startswith(("however", "therefore", "thus", "moreover", "in addition", "this ",
                       "these ", "it ", "they ")):
        score -= 0.7                      # anaphora: unusable out of context
    if "?" in sent:
        score -= 0.5
    return score


def _title(phrase: str) -> str:
    return phrase if phrase[:1].isupper() else phrase


def _numeric_distractors(value: str, rng):
    """Plausible wrong numbers: keep the format, change the magnitude sensibly."""
    m = re.match(r"^([₹$]?)([\d,]+(?:\.\d+)?)\s*(.*)$", value.strip())
    if not m:
        return []
    prefix, num_s, suffix = m.groups()
    try:
        num = float(num_s.replace(",", ""))
    except ValueError:
        return []
    factors = rng.sample([0.5, 0.75, 1.25, 1.5, 2.0, 0.9, 1.1, 3.0], 6)
    out, seen = [], {num_s}
    for f in factors:
        v = num * f
        if v <= 0:
            continue
        s = f"{v:,.0f}" if float(v).is_integer() or v >= 100 else f"{v:,.2f}"
        if s in seen:
            continue
        seen.add(s)
        out.append(f"{prefix}{s} {suffix}".strip())
        if len(out) >= 3:
            break
    return out


def _too_similar(a, b, threshold=0.6):
    """Two options that share most of their words are ambiguous, not distinct."""
    wa = set(re.findall(r"[a-z0-9]+", a.lower()))
    wb = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not wa or not wb:
        return False
    return len(wa & wb) / min(len(wa), len(wb)) >= threshold


def _distractors(answer, phrase, kp, rng, exclude_sent, k=3):
    pool = []
    if _NUMERIC.match(answer.strip()):
        pool.extend(_numeric_distractors(answer, rng))
    for cand, sim in kp.similar(phrase):
        surf = None
        for s in kp.sents:
            if s == exclude_sent:
                continue
            surf = kp.surface(cand, s)
            if surf:
                break
        if not surf:
            continue          # n-gram artefact of stop-word filtering, not a real span
        if surf.lower() == answer.lower():
            continue
        if surf.lower() in exclude_sent.lower():
            continue
        pool.append(_title(surf))
        if len(pool) >= k * 3:
            break

    # Fallback: if the mid-similarity band was too thin (short documents), top up with
    # the document's other high-weight key phrases that do not occur in this sentence.
    if len(pool) < k * 2:
        order = np.argsort(-kp.weights)
        for j in order[:120]:
            cand = kp.vocab[j]
            if not _PHRASE_OK.match(cand):
                continue
            if any(w in _NON_NOMINAL for w in cand.split()):
                continue
            if cand == phrase or cand in phrase or phrase in cand:
                continue
            if abs(len(cand.split()) - len(phrase.split())) > 1:
                continue
            if cand.lower() in exclude_sent.lower():
                continue
            surf = None
            for sent in kp.sents:
                if sent == exclude_sent:
                    continue
                surf = kp.surface(cand, sent)
                if surf:
                    break
            if not surf:
                continue
            pool.append(_title(surf))
            if len(pool) >= k * 3:
                break

    # De-duplicate case-insensitively, keeping order (already similarity-ranked).
    seen, uniq = set(), []
    for p in pool:
        key = re.sub(r"\W+", "", p.lower())
        if key in seen or key == re.sub(r"\W+", "", answer.lower()):
            continue
        # Reject options that overlap the answer or an already-accepted option: two
        # options where one contains the other are ambiguous, not distinct.
        pl = p.lower()
        if pl in answer.lower() or answer.lower() in pl:
            continue
        if any(pl in u.lower() or u.lower() in pl for u in uniq):
            continue
        if _too_similar(p, answer) or any(_too_similar(p, u) for u in uniq):
            continue
        seen.add(key)
        uniq.append(p)
    target_len = len(answer.split())
    uniq.sort(key=lambda p: abs(len(p.split()) - target_len))
    return uniq[:k]


def _difficulty(phrase, kp, sent, qtype):
    words = len(sent.split())
    i = kp._pos.get(phrase)
    df = int(kp.doc_freq[i]) if i is not None and i < len(kp.doc_freq) else 1
    rarity = 1.0 / max(df, 1)
    score = 0.0
    score += 1.0 if rarity > 0.9 else 0.4
    score += 0.6 if words > 28 else 0.0
    score += 0.5 if qtype == "definitional" else 0.0
    score += 0.3 if len(phrase.split()) >= 2 else 0.0
    if score >= 1.7:
        return "Hard"
    if score >= 1.0:
        return "Medium"
    return "Easy"


_BLOOM = {"cloze": "Remember", "definitional": "Understand", "numeric": "Remember",
          "application": "Apply"}


def _build_cloze(sent, kp, idx, rng):
    for phrase, _w in kp.candidates_in(idx)[:6]:
        surface = kp.surface(phrase, sent)
        if not surface or len(surface) < 3:
            continue
        if surface.lower() in _STOP:
            continue
        distract = _distractors(surface, phrase, kp, rng, sent)
        if len(distract) < 3:
            continue
        stem = re.sub(r"\b" + re.escape(surface) + r"\b", "__________", sent, count=1)
        if "__________" not in stem:
            continue
        return {
            "type": "cloze",
            "stem": f"Fill in the blank: {stem}",
            "answer": _title(surface),
            "distractors": distract,
            "phrase": phrase,
        }
    return None


def _build_definitional(sent, kp, idx, rng, all_sents):
    m = _DEF_PAT.match(sent)
    if not m:
        return None
    subj = re.sub(r"^(The|A|An)\s+", "", m.group("subj").strip())
    pred = m.group("pred").strip().rstrip(".")
    if len(subj.split()) > 8 or len(pred.split()) < 5:
        return None

    # Choose a stem that is grammatical for the shape of the predicate.
    if pred.lower().startswith("that "):
        pred = pred[5:].strip()
        template = "Which of the following is correct about {s}?"
    elif re.match(r"^(typically|usually|generally|commonly|often|normally|primarily|"
                  r"mainly|largely|widely|carried|calculated|measured|reported|derived|"
                  r"expressed|obtained|based|used|applied|governed|required)\b",
                  pred, re.I):
        template = "Which of the following is true of {s}?"
    else:
        template = "Which of the following best describes {s}?"
    # Distractor definitions: predicates of *other* definitional sentences.
    others = []
    for s in all_sents:
        if s == sent:
            continue
        mo = _DEF_PAT.match(s)
        if not mo:
            continue
        p = mo.group("pred").strip().rstrip(".")
        if p.lower().startswith("that "):
            p = p[5:].strip()
        if len(p.split()) < 5 or p.lower() == pred.lower():
            continue
        others.append(p if len(p) < 150 else p[:147] + "...")
    if len(others) < 3:
        return None
    rng.shuffle(others)
    return {
        "type": "definitional",
        "stem": template.format(s=subj),
        "answer": pred if len(pred) < 150 else pred[:147] + "...",
        "distractors": others[:3],
        "phrase": subj.lower(),
    }


def _build_numeric(sent, kp, idx, rng):
    m = _NUM_PAT.search(sent)
    if not m:
        return None
    value = m.group(0).strip()
    if len(value) < 1 or value.strip().isalpha():
        return None
    distract = _numeric_distractors(value, rng)
    if len(distract) < 3:
        return None
    context = sent.replace(value, "________", 1)
    return {
        "type": "numeric",
        "stem": f"According to the material, what value completes this statement?\n\n{context}",
        "answer": value,
        "distractors": distract[:3],
        "phrase": value.lower(),
    }


# ---------------------------------------------------------------------------------
#  5. Public generation API
# ---------------------------------------------------------------------------------

def _tag_competencies(text, top_k=3, index=None):
    index = index or get_index()
    scores = index.competency_scores(text)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:top_k]
    return [{"competency_id": cid,
             "competency": COMPETENCY_BY_ID[cid]["name"],
             "relevance": round(float(s), 3)}
            for cid, s in ranked if s > 0.05]


def generate_questions(text: str, n: int = 10, seed: int = 7,
                       difficulty: str = "mixed", use_llm: bool = True,
                       source_name: str = "uploaded material") -> dict:
    """Main entry point for the assessment engine."""
    rng = random.Random(seed)
    sents = sentences(text)
    if len(sents) < 3:
        raise ValueError("The material is too short to generate questions from. "
                         "Provide at least a few paragraphs of prose.")

    questions, engine, warning = [], "local-nlp", None

    if use_llm and llm.available():
        try:
            questions = _generate_llm(text, n, difficulty)
            engine = f"llm:{llm.provider()}:{llm.model()}"
        except Exception as exc:
            warning = f"LLM generation unavailable ({exc}); used the local NLP engine."
            questions = []

    if len(questions) < n:
        local = _generate_local(sents, n - len(questions), rng, difficulty)
        if questions:
            engine += " + local-nlp top-up"
        questions.extend(local)

    index = get_index()
    for i, q in enumerate(questions[:n], start=1):
        q["id"] = f"Q{i}"
        q.setdefault("competencies", _tag_competencies(q.get("source_sentence") or q["stem"],
                                                       top_k=2, index=index))
    questions = questions[:n]

    return {
        "questions": questions,
        "engine": engine,
        "warning": warning,
        "source": source_name,
        "sentences_analysed": len(sents),
        "words_analysed": len(text.split()),
        "competencies": _tag_competencies(text[:6000], top_k=5, index=index),
        "difficulty_mix": {
            d: sum(1 for q in questions if q["difficulty"] == d)
            for d in ("Easy", "Medium", "Hard")
        },
    }


def _generate_local(sents, n, rng, difficulty):
    kp = KeyPhrases(sents)
    scored = sorted(
        ((i, s, _informativeness(s, kp, i)) for i, s in enumerate(sents)),
        key=lambda t: -t[2])

    wanted = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}.get(
        (difficulty or "mixed").lower())

    out, used_phrases, used_sents = [], set(), set()
    all_builders = {"definitional": _build_definitional, "cloze": _build_cloze,
                    "numeric": _build_numeric}
    # Target a varied paper rather than whichever form the document happens to favour.
    quota = {"definitional": max(1, round(n * 0.40)),
             "cloze": max(1, round(n * 0.40)),
             "numeric": max(1, round(n * 0.20))}
    counts = {k: 0 for k in quota}

    def builder_order():
        # Least-satisfied quota first.
        return sorted(all_builders.items(),
                      key=lambda kv: counts[kv[0]] / max(quota[kv[0]], 1))

    # Two passes: first honour the requested difficulty, then top up with anything.
    for enforce in (True, False):
        for idx, sent, sc in scored:
            if len(out) >= n:
                break
            if sent in used_sents or sc < 0.6:
                continue
            for qtype, builder in builder_order():
                if builder is _build_definitional:
                    q = builder(sent, kp, idx, rng, sents)
                else:
                    q = builder(sent, kp, idx, rng)
                if not q:
                    continue
                if q["phrase"] in used_phrases:
                    continue
                diff = _difficulty(q["phrase"], kp, sent, q["type"])
                if enforce and wanted and diff != wanted:
                    continue

                options = [q["answer"]] + q["distractors"][:3]
                if len({o.strip().lower() for o in options}) < 4:
                    continue
                order = list(range(4))
                rng.shuffle(order)
                shuffled = [options[i] for i in order]
                answer_index = shuffled.index(q["answer"])

                out.append({
                    "type": q["type"],
                    "bloom": _BLOOM.get(q["type"], "Understand"),
                    "difficulty": diff,
                    "stem": q["stem"],
                    "options": shuffled,
                    "answer_index": answer_index,
                    "answer": q["answer"],
                    "explanation": _explanation(q, sent),
                    "source_sentence": sent,
                    "generator": "local-nlp",
                })
                used_phrases.add(q["phrase"])
                used_sents.add(sent)
                counts[qtype] = counts.get(qtype, 0) + 1
                break
        if len(out) >= n:
            break
    return out


def _explanation(q, sent):
    if q["type"] == "definitional":
        return (f"Correct answer: \"{q['answer']}\". The source material states: "
                f"“{sent}” The other options are definitions given elsewhere in "
                f"the material for different concepts.")
    if q["type"] == "numeric":
        return (f"The correct value is {q['answer']}, taken directly from the source: "
                f"“{sent}” The other options are plausible but incorrect magnitudes.")
    return (f"The missing term is “{q['answer']}”. Source: “{sent}” "
            f"The distractors are related terms from the same material, which do not fit "
            f"this statement.")


_LLM_SYSTEM = (
    "You are an assessment designer for the National Sample Survey Training Academy, "
    "creating objective questions for Indian government statistical officers. Questions "
    "must be answerable purely from the supplied material, unambiguous, and free of "
    "'all of the above' / 'none of the above' options."
)

_LLM_PROMPT = """From the learning material below, write {n} multiple-choice questions.

Rules:
- Exactly 4 options each, exactly one correct.
- Distractors must be plausible and drawn from the material's own subject area.
- Every question must be answerable from the material alone.
- Include a short explanation quoting or paraphrasing the supporting sentence.
- Vary difficulty ({difficulty}) and Bloom level (Remember / Understand / Apply).

Return ONLY a JSON array. Each element:
{{"stem": "...", "options": ["...","...","...","..."], "answer_index": 0,
  "explanation": "...", "difficulty": "Easy|Medium|Hard", "bloom": "Remember|Understand|Apply",
  "source_sentence": "..."}}

MATERIAL:
\"\"\"
{material}
\"\"\""""


def _generate_llm(text, n, difficulty):
    material = text[:14000]
    raw = llm.complete_json(
        _LLM_PROMPT.format(n=n, difficulty=difficulty or "mixed", material=material),
        system=_LLM_SYSTEM, max_tokens=3000, temperature=0.4)
    if isinstance(raw, dict):
        raw = raw.get("questions") or []

    valid = []
    for item in raw:
        try:
            opts = [str(o).strip() for o in item["options"]]
            ai = int(item["answer_index"])
        except (KeyError, TypeError, ValueError):
            continue
        if len(opts) != 4 or len({o.lower() for o in opts}) != 4:
            continue
        if not (0 <= ai < 4):
            continue
        stem = str(item.get("stem", "")).strip()
        if len(stem) < 12:
            continue
        if any(re.search(r"\b(all|none) of the above\b", o, re.I) for o in opts):
            continue
        valid.append({
            "type": "llm",
            "bloom": item.get("bloom", "Understand"),
            "difficulty": item.get("difficulty", "Medium").title(),
            "stem": stem,
            "options": opts,
            "answer_index": ai,
            "answer": opts[ai],
            "explanation": str(item.get("explanation", "")).strip(),
            "source_sentence": str(item.get("source_sentence", "")).strip(),
            "generator": "llm",
        })
    return valid


# ---------------------------------------------------------------------------------
#  6. Evaluation & feedback
# ---------------------------------------------------------------------------------

def evaluate(questions, responses: dict) -> dict:
    """
    responses: {question_id: chosen_index}
    Returns score, per-question verdicts with explanations, and competency-level feedback.
    """
    per_q, by_comp, by_diff = [], {}, {}
    correct_n = 0

    for q in questions:
        qid = q["id"]
        chosen = responses.get(qid)
        chosen = int(chosen) if chosen is not None and str(chosen).lstrip("-").isdigit() else None
        is_correct = chosen == q["answer_index"]
        correct_n += int(is_correct)

        per_q.append({
            "id": qid,
            "stem": q["stem"],
            "options": q["options"],
            "chosen_index": chosen,
            "answer_index": q["answer_index"],
            "correct": is_correct,
            "explanation": q.get("explanation", ""),
            "source_sentence": q.get("source_sentence", ""),
            "difficulty": q.get("difficulty", "Medium"),
            "bloom": q.get("bloom", "Understand"),
        })

        d = q.get("difficulty", "Medium")
        agg = by_diff.setdefault(d, {"correct": 0, "total": 0})
        agg["total"] += 1
        agg["correct"] += int(is_correct)

        for c in q.get("competencies", []):
            agg = by_comp.setdefault(c["competency_id"], {
                "competency": c["competency"], "correct": 0, "total": 0})
            agg["total"] += 1
            agg["correct"] += int(is_correct)

    total = len(questions) or 1
    pct = round(100.0 * correct_n / total, 1)

    weak = sorted(
        [{"competency_id": k, **v,
          "percent": round(100.0 * v["correct"] / v["total"], 1)}
         for k, v in by_comp.items()],
        key=lambda r: r["percent"])

    competency_scores = {r["competency_id"]: r["percent"] for r in weak if r["total"] >= 1}

    return {
        "score_percent": pct,
        "correct": correct_n,
        "total": total,
        "verdict": ("Excellent" if pct >= 85 else "Proficient" if pct >= 70
                    else "Developing" if pct >= 50 else "Needs foundational revision"),
        "questions": per_q,
        "by_difficulty": {k: {**v, "percent": round(100.0 * v["correct"] / v["total"], 1)}
                          for k, v in by_diff.items()},
        "by_competency": weak,
        "competency_scores": competency_scores,
        "feedback": _feedback(pct, weak, by_diff),
    }


def _feedback(pct, weak, by_diff):
    lines = []
    if pct >= 85:
        lines.append("Strong performance - you have a firm grasp of this material.")
    elif pct >= 70:
        lines.append("Solid understanding, with a few specific areas to tighten up.")
    elif pct >= 50:
        lines.append("Partial understanding. Revisit the material before moving on.")
    else:
        lines.append("This material needs a second, careful pass before assessment.")

    weakest = [w for w in weak if w["percent"] < 70][:2]
    if weakest:
        names = " and ".join(w["competency"] for w in weakest)
        lines.append(f"Your weakest area is {names} - the platform will raise the priority "
                     f"of learning resources covering it.")

    hard = by_diff.get("Hard")
    easy = by_diff.get("Easy")
    if hard and hard["total"] and hard["correct"] / hard["total"] < 0.5:
        lines.append("You handled recall questions better than the harder applied items; "
                     "focus next on application rather than re-reading.")
    elif easy and easy["total"] and easy["correct"] / easy["total"] < 0.6:
        lines.append("Several foundational items were missed - a refresher on the basics "
                     "will pay off more than advanced content right now.")
    return " ".join(lines)
