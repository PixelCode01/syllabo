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
    "Without one, pass study material with --content-file and Syllabo will "
    "build fill-in-the-blank questions from it."
)


def _sentences(text: str) -> List[str]:
    parts = (re.sub(r"\s+", " ", s).strip(" -*•\t") for s in SENTENCE_RE.split(text or ""))
    return [s for s in parts if 6 <= len(s.split()) <= 40]


def _key_term(sentence: str) -> Optional[str]:
    """The most specific-looking word: prefer capitalised or technical terms, then length."""
    words = [w.strip("-/") for w in WORD_RE.findall(sentence)]
    candidates = [w for w in words[1:] if w.lower() not in STOPWORDS and len(w) >= 4] or \
                 [w for w in words if w.lower() not in STOPWORDS and len(w) >= 4]
    if not candidates:
        return None
    return max(candidates, key=lambda w: (w[0].isupper() or any(c.isdigit() for c in w), len(w)))


def make_cloze_questions(content: str, num_questions: int = 5, seed: Optional[int] = 0) -> List[Dict]:
    rng = random.Random(seed)
    items = []
    for sentence in _sentences(content):
        term = _key_term(sentence)
        if term:
            items.append((sentence, term))
    terms = sorted({t for _, t in items}, key=str.lower)

    questions = []
    used = set()
    for sentence, term in items:
        if term.lower() in used:
            continue
        distractors = [t for t in terms if t.lower() != term.lower()]
        if len(distractors) < 3:
            continue
        used.add(term.lower())
        # Wrong answers that look like the right one (same capitalisation,
        # similar length) make the question about meaning, not word shape.
        distractors.sort(key=lambda t: (t[0].isupper() != term[0].isupper(), abs(len(t) - len(term)), rng.random()))
        options = distractors[:3] + [term]
        rng.shuffle(options)
        blanked = re.sub(rf"\b{re.escape(term)}\b", "_____", sentence, count=1)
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
