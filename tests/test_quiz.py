import asyncio

from src.cloze import make_cloze_questions
from src.quiz_generator import QuizGenerator

NOTES = """Paging divides physical memory into fixed-size blocks called frames.
The page table maps each virtual page number to a physical frame number.
A Translation Lookaside Buffer caches recent page table entries for speed.
Segmentation divides a program into variable-sized logical units.
Thrashing happens when a system spends more time swapping than executing instructions."""


class NoKey:
    use_gemini = False


def test_cloze_questions_hide_a_term_and_include_it_in_options():
    questions = make_cloze_questions(NOTES, 3)
    assert len(questions) == 3
    for q in questions:
        answer = q["options"][q["correct_answer"]]
        assert "_____" in q["question"]
        assert answer in q["explanation"] and answer not in q["question"]
        assert len(set(q["options"])) == 4


def test_cloze_is_deterministic_and_skips_short_text():
    assert make_cloze_questions(NOTES, 2) == make_cloze_questions(NOTES, 2)
    assert make_cloze_questions("Too short.", 3) == []


def test_without_key_quiz_from_content_uses_cloze():
    quiz = asyncio.run(QuizGenerator(NoKey(), None).generate_quiz_from_content(NOTES, "OS", 2))
    assert len(quiz["questions"]) == 2
    assert all(q["question"].startswith("Fill in the blank") for q in quiz["questions"])
    assert "Option A" not in str(quiz)


def test_without_key_topic_quiz_explains_instead_of_inventing():
    quiz = asyncio.run(QuizGenerator(NoKey(), None).generate_quiz("Paging", 3))
    assert quiz["questions"] == []
    assert "--content-file" in quiz["error"]


def test_too_little_material_gives_an_error():
    quiz = asyncio.run(QuizGenerator(NoKey(), None).generate_quiz_from_content("Short note here.", "x", 3))
    assert quiz["questions"] == [] and quiz["error"]


def test_adaptive_fallback_builds_real_questions():
    from src.adaptive_quiz_engine import AdaptiveQuizEngine
    engine = AdaptiveQuizEngine.__new__(AdaptiveQuizEngine)
    questions = engine._generate_fallback_questions("OS", 2, NOTES)
    assert len(questions) == 2
    q = questions[0]
    assert q.question_type == "multiple_choice"
    assert q.options[q.correct_answer] in q.explanation
    assert engine._generate_fallback_questions("OS", 2, "") == []


def test_key_sentences_keep_order_and_limit():
    from src.cloze import key_sentences
    picked = key_sentences(NOTES, 2)
    assert len(picked) == 2
    sentences = [s.strip() for s in NOTES.splitlines()]
    assert sentences.index(picked[0]) < sentences.index(picked[1])
    assert key_sentences("", 3) == []


def test_generic_notes_come_from_the_content():
    from src.notes_generator import NotesGenerator
    notes = NotesGenerator.__new__(NotesGenerator)._generate_template_notes(NOTES, "Operating Systems")
    assert notes and all(n in NOTES.replace("\n", " ") for n in notes)
