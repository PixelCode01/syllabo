"""Fill-in-the-blank questions built from study material, without any AI.

Each question takes a sentence from the text, hides its most specific term and
offers that term with three others from the same text as the choices.
"""
import random
import re
from typing import Dict, List, Optional

STOPWORDS = set("""
a an and are as at be been being but by can could do does for from had has have how if in into is it its
may might more most must not of on or our should so such than that the their them then there these they this
those to was were what when where which while who will with would you your also used use using each other many
""".split())

SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#/-]{2,}")
NO_AI_MESSAGE = (
    "Quizzes on a topic name need a Gemini key (python main.py config). "
    "Without one, save notes on the topic (python main.py notes add --topic ...) "
    "or pass study material with --content-file, and Syllabo will build "
    "fill-in-the-blank questions from them."
)


def _sentences(text: str) -> List[str]:
    parts = (re.sub(r"\s+", " ", s).strip(" -*•\t") for s in SENTENCE_RE.split(text or ""))
    return [s for s in parts if 6 <= len(s.split()) <= 40]


def _stem(word: str) -> str:
    """Crude plural folding so 'process' and 'processes' count as one word."""
    word = word.lower()
    for suffix in ("ies", "es", "s"):
        if suffix == "s" and word.endswith("ss"):
            continue
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def _key_term(sentence: str, doc_freq: Optional[Dict[str, int]] = None) -> Optional[str]:
    terms = _key_terms(sentence, doc_freq)
    return terms[0] if terms else None


def _key_terms(sentence: str, doc_freq: Optional[Dict[str, int]] = None) -> List[str]:
    """The words most worth asking about, best first.

    Longer words are more specific, and a word that comes up in a few sentences
    of the material is one of its subject terms, so that earns a bonus. The first
    word of a sentence is only used when it is such a subject term, since
    capitalisation there means nothing.
    """
    doc_freq = doc_freq or {}
    words = [w.strip("-/") for w in WORD_RE.findall(sentence)]
    candidates = [w for w in words if w.lower() not in STOPWORDS and len(w) >= 4]
    if not candidates:
        return []

    def score(index_word):
        index, w = index_word
        freq = doc_freq.get(_stem(w), 1)
        if index == 0 and freq < 2:
            return -1
        technical = w[0].isupper() and index > 0 or any(c.isdigit() for c in w)
        return len(w) + 4 * (min(freq, 3) - 1) + (3 if technical else 0)

    positions = [(words.index(w), w) for w in dict.fromkeys(candidates)]
    return [w for _, w in sorted(positions, key=score, reverse=True) if score((_, w)) >= 0]


def _document_frequency(sentences: List[str]) -> Dict[str, int]:
    freq: Dict[str, int] = {}
    for sentence in sentences:
        for stem in {_stem(w.strip("-/")) for w in WORD_RE.findall(sentence) if w.lower() not in STOPWORDS}:
            freq[stem] = freq.get(stem, 0) + 1
    return freq


def make_cloze_questions(content: str, num_questions: int = 5, seed: Optional[int] = 0) -> List[Dict]:
    if num_questions <= 0:
        return []
    rng = random.Random(seed)
    sentences = _sentences(content)
    doc_freq = _document_frequency(sentences)
    items = []
    for sentence in sentences:
        terms = _key_terms(sentence, doc_freq)
        if terms:
            items.append((sentence, terms))
    # Wrong options come from the other subject terms of the material: the
    # blanked words plus the most frequent remaining ones.
    surface = {}
    for sentence in sentences:
        for w in WORD_RE.findall(sentence):
            w = w.strip("-/")
            if w.lower() not in STOPWORDS and len(w) >= 4 and doc_freq.get(_stem(w), 0) >= 2:
                surface.setdefault(_stem(w), w.lower())
    pool = {ts[0] for _, ts in items} | set(sorted(surface.values(), key=lambda w: -doc_freq[_stem(w)])[:12])
    if len({_stem(t) for t in pool}) < 6:
        # Short material (a few lines of notes): fill up with its longer words.
        extra = sorted({t for _, ts in items for t in ts if len(t) >= 5}, key=lambda t: (-len(t), t))
        pool |= set(extra[:12])
    terms = sorted(pool, key=lambda t: (-doc_freq.get(_stem(t), 1), t.lower(), t))

    questions = []
    used = set()
    for sentence, ranked in items:
        # Ask about the best word that hasn't been asked about yet.
        term = next((t for t in ranked if _stem(t) not in used), None)
        if term is None:
            continue
        distractors, stems = [], {_stem(term)}
        for t in terms:                      # no two options that are forms of one word
            if _stem(t) not in stems:
                distractors.append(t); stems.add(_stem(t))
        if len(distractors) < 3:
            continue
        used.add(_stem(term))
        # Wrong answers that look like the right one (same capitalisation,
        # similar length) make the question about meaning, not word shape.
        distractors.sort(key=lambda t: (t[0].isupper() != term[0].isupper(), abs(len(t) - len(term)), rng.random()))
        options = distractors[:3] + [term]
        rng.shuffle(options)
        # Lookarounds instead of \b so terms ending in + or # (e.g. libstdc++) still blank.
        blanked = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])", "_____", sentence, count=1)
        if "_____" not in blanked:
            continue
        questions.append({
            "question": f"Fill in the blank: {blanked}",
            "type": "multiple_choice",
            "options": options,
            "correct_answer": options.index(term),
            "explanation": sentence,
        })
        if len(questions) >= num_questions:
            break
    return questions


def key_sentences(content: str, count: int = 5) -> List[str]:
    """The sentences that share the most terms with the rest of the text, in their original order.

    A plain extractive summary, used for notes when no model is available.
    """
    sentences = _sentences(content)
    if not sentences:
        return []
    freq: Dict[str, int] = {}
    tokens = []
    for sentence in sentences:
        words = [w.lower() for w in WORD_RE.findall(sentence) if w.lower() not in STOPWORDS]
        tokens.append(words)
        for w in set(words):
            freq[w] = freq.get(w, 0) + 1
    scores = [
        (sum(freq[w] for w in set(words)) / (len(words) ** 0.5 or 1), i)
        for i, words in enumerate(tokens) if words
    ]
    best = sorted(sorted(scores, reverse=True)[:count], key=lambda pair: pair[1])
    return [sentences[i] for _, i in best]
