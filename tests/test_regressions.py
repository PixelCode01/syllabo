import asyncio
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from types import SimpleNamespace

from src.activity_log import ActivityLog
from src.bookmark_manager import BookmarkManager
from src.cloze import make_cloze_questions
from src.database import SyllaboDatabase
from src.export_system import ExportSystem
from src.feedback_system import FeedbackSystem
from src.goals_manager import GoalsManager, measure
from src.notes_generator import NotesGenerator
from src.outline_parser import extract_outline
from src.persistent_quiz_manager import PersistentQuizManager
from src.progress_dashboard import ProgressDashboard
from src.quiz_generator import QuizGenerator
from src.resource_manager import ResourceManager
from src.spaced_repetition import SpacedRepetitionEngine
from src.study_session_manager import StudySessionManager
from src.syllabus_parser import SyllabusParser
from src.topic_notes import TopicNotes
from src.topic_video_search import TopicVideoSearch
from src.video_analyzer import VideoAnalyzer
from src.youtube_client import YouTubeClient


REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(REPO, "main.py")


def run_cli(args, cwd, stdin_data=""):
    env = {**os.environ, "SYLLABO_SKIP_SETUP": "1", "GEMINI_API_KEY": ""}
    return subprocess.run(
        [sys.executable, MAIN] + args,
        cwd=cwd,
        input=stdin_data,
        text=True,
        capture_output=True,
        env=env,
        timeout=15,
    )


def test_review_empty_analytics_and_case_duplicates(tmp_path):
    engine = SpacedRepetitionEngine(data_file=str(tmp_path / "sr.json"))
    analytics = engine.get_learning_analytics()
    assert analytics["total_reviews"] == 0
    assert analytics["average_interval"] == 0

    assert engine.add_topic("Graphs")
    assert not engine.add_topic("graphs")
    assert not engine.add_topic("  GRAPHS  ")
    assert len(engine.items) == 1


def test_review_stats_formats_and_help(tmp_path):
    r = run_cli(["review", "stats"], str(tmp_path))
    assert "ERROR:" not in r.stdout
    assert "Total Reviews" in r.stdout

    h = run_cli(["review", "help"], str(tmp_path))
    assert "review add" in h.stdout and "review stats" in h.stdout

    run_cli(["review", "add", "--topic", "Graphs"], str(tmp_path))
    j = run_cli(["review", "stats", "--format", "json"], str(tmp_path))
    data = json.loads(j.stdout)
    assert data[0]["total_topics"] == 1 and data[0]["total_reviews"] == 0

    c = run_cli(["review", "stats", "--format", "csv"], str(tmp_path))
    assert "total_topics" in c.stdout.splitlines()[0]


def test_session_zero_duration_and_suggest_next_topic(tmp_path):
    sr = SpacedRepetitionEngine(data_file=str(tmp_path / "sr.json"))
    sr.add_topic("Graphs")
    sr.items["Graphs"].next_review = (datetime.now() - timedelta(hours=1)).isoformat()

    mgr = StudySessionManager(
        spaced_repetition=sr,
        state_file=str(tmp_path / "session.json"),
        activity=ActivityLog(str(tmp_path / "activity.jsonl")),
    )
    assert mgr.suggest_next_topic() == "Graphs"

    mgr.start_study_session("Trees", 0)
    summary = mgr.end_session()
    assert summary["focus_score"] == 1.0


def test_cli_validation_and_output_dirs(tmp_path):
    s = run_cli(["session", "start", "--topic", "Trees", "--duration", "0"], str(tmp_path))
    assert "at least 1 minute" in s.stdout

    g = run_cli(["goals", "create", "--title", "Bad", "--type", "daily", "--target", "-5", "--unit", "minutes"], str(tmp_path))
    assert "at least 1" in g.stdout

    q = run_cli(["quiz", "--topic", "Paging", "--print", "--num-questions", "0"], str(tmp_path))
    assert "at least 1" in q.stdout

    n = run_cli(["notes", "add", "--topic", "   ", "--text", "hello"], str(tmp_path))
    assert "ERROR:" not in n.stdout
    assert "topic name" in n.stdout

    run_cli(["notes", "add", "--topic", "Paging", "--text", "Paging splits memory."], str(tmp_path))
    d = run_cli(["notes", "delete", "--topic", "Paging", "--number", "0"], str(tmp_path))
    assert "number 0" in d.stdout

    e = run_cli(["notes", "export", "--out", "subnotes/notes.md"], str(tmp_path))
    assert "ERROR:" not in e.stdout
    assert (tmp_path / "subnotes" / "notes.md").is_file()

    run_cli(["analyze", "--text", "Unit 1: Trees\nUnit 2: Graphs"], str(tmp_path))
    p = run_cli(["plan", "--exam", "2027-01-15", "--out", "subplan/plan.ics"], str(tmp_path))
    assert "ERROR:" not in p.stdout
    assert (tmp_path / "subplan" / "plan.ics").is_file()


def test_bookmarks_no_overwrite_and_delete(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bm = BookmarkManager()
    id1 = bm.add_bookmark("a", "Vid 1", "1:00", "first", "OS")
    id2 = bm.add_bookmark("b", "Vid 2", "2:00", "second", "OS")
    assert id1 != id2
    assert len(bm.get_all_bookmarks()) == 2
    assert bm._parse_timestamp("-1:30") == 0
    assert bm.delete_bookmark(id1)
    assert [b.id for b in bm.get_all_bookmarks()] == [id2]


def test_goals_and_database_bare_filenames(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    gm = GoalsManager(goals_file="goals.json")
    gm.create_goal("Study", "", "daily", 10, "minutes")
    assert (tmp_path / "goals.json").is_file()
    assert measure("minutes", [{"kind": "session", "minutes": None}]) == 0

    db = SyllaboDatabase(db_path="syllabo.db")
    id1 = db.save_syllabus("First", "a")
    id2 = db.save_syllabus("Second", "b")
    assert [s["id"] for s in db.get_recent_syllabi(2)] == [id2, id1]


def test_progress_dashboard_handles_incomplete_entries(tmp_path):
    log = ActivityLog(str(tmp_path / "activity.jsonl"))
    log.add("quiz", title="Partial")
    log.add("session", topic="OS", minutes=None)
    engine = SpacedRepetitionEngine(data_file=str(tmp_path / "sr.json"))
    summary = ProgressDashboard(spaced_repetition=engine, activity=log).get_progress_summary()
    assert summary["quizzes_taken"] == 1
    assert summary["study_minutes"] == 0


def test_outline_brackets_and_cloze_symbols():
    topics = extract_outline("Unit 1: Deadlocks [banker, graph], Memory (paging and frames)")
    assert [t["name"] for t in topics] == ["Deadlocks [banker, graph]", "Memory (paging and frames)"]

    notes = (
        "The libstdc++ library implements standard containers for modern systems programming.\n"
        "A compiler translates source files into executable machine instructions quickly.\n"
        "Linkers resolve external symbol references across multiple object modules reliably.\n"
        "Debuggers inspect runtime stack frames and local variable values safely.\n"
    )
    assert make_cloze_questions(notes, 0) == []
    qs = make_cloze_questions(notes, 4)
    for q in qs:
        assert "_____" in q["question"]
        ans = q["options"][q["correct_answer"]]
        assert ans in q["explanation"]


def test_topic_notes_ignores_malformed_entries(tmp_path):
    path = tmp_path / "notes.json"
    path.write_text(json.dumps({"bad": "not a dict", "empty": {"topic": "Empty", "notes": "oops"}}))
    tn = TopicNotes(str(path))
    assert tn.topics() == []
    assert tn.get("bad") == []
    assert tn.add("bad", "fixed") == 1


def test_quiz_validator_and_persistent_zero(tmp_path):
    qg = QuizGenerator(SimpleNamespace(use_gemini=False), None)
    assert not qg._validate_question({"question": "Q?", "type": "multiple_choice", "options": ["a", "b"], "correct_answer": "0"})
    assert not qg._validate_question({"question": "Q?", "type": "multiple_choice", "options": ["a", "b"], "correct_answer": True})
    assert qg._validate_question({"question": "Q?", "type": "multiple_choice", "options": ["a", "b"], "correct_answer": 1})
    assert not qg._check_short_answer("anything", "   ")
    assert qg.take_quiz({"topic": "Empty", "questions": []})["score"] == 0.0

    pqm = PersistentQuizManager(SimpleNamespace(use_gemini=False), data_dir=str(tmp_path))
    pqm.quizzes_dir.joinpath("q1.json").write_text(json.dumps({"id": "q1", "title": "Empty", "questions": []}))
    assert pqm.save_quiz_attempt("q1", 0, 0, [])


def test_parser_trailing_list_and_export_html_escape(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    topics = SyllabusParser()._extract_list_topics("- First item\n- Second item\n- Third item")
    assert len(topics) == 1 and len(topics[0]["subtopics"]) == 3

    exp = ExportSystem()
    path = exp.export_all_topics(
        {"A & B <C>": [{"id": "x1", "title": "<script>alert(1)</script>", "view_count": None, "type": None, "composite_score": 8.2}]},
        "html",
        "sub/out.html",
    )
    html_text = (tmp_path / path).read_text(encoding="utf-8")
    assert "<script>" not in html_text
    assert "&lt;script&gt;" in html_text
    assert "A &amp; B &lt;C&gt;" in html_text

    rm = ResourceManager(data_dir=str(tmp_path / "data"))
    rm.exports_dir = tmp_path / "exports"
    rm.save_learning_resources("A <B>", {"videos": [{"title": "<b>v</b>", "view_count": None, "id": "1"}]})
    out_html = next((tmp_path / "exports").glob("*.html")).read_text(encoding="utf-8")
    assert "<b>v</b>" not in out_html and "&lt;b&gt;v&lt;/b&gt;" in out_html


def test_youtube_dedup_empty_titles_and_video_analyzer_empty():
    yt = YouTubeClient()
    unique = yt._remove_duplicate_videos([{"id": "1", "title": ""}, {"id": "2", "title": ""}])
    assert len(unique) == 2

    va = VideoAnalyzer(SimpleNamespace(use_gemini=False))
    recs = va._generate_content_recommendations([], set(), [], "OS")
    assert isinstance(recs, list)

    tvs = TopicVideoSearch()
    variations = tvs._generate_search_variations("Operating Systems")
    assert not any("calculus" in v.lower() for v in variations)


def test_notes_generator_preserves_leading_digits():
    class FakeAI:
        async def get_completion(self, prompt):
            return "1. 2FA adds a second layer.\n10. 3NF removes transitive deps.\n- 8086 uses segmented memory."

    notes = asyncio.run(NotesGenerator(FakeAI())._generate_notes("content", "Security"))
    assert notes == [
        "2FA adds a second layer.",
        "3NF removes transitive deps.",
        "8086 uses segmented memory.",
    ]


def test_feedback_corrupt_file(tmp_path):
    path = tmp_path / "feedback.json"
    path.write_text("{bad")
    fb = FeedbackSystem(str(path))
    assert fb.feedback_data == {"videos": {}, "topics": {}}
    fb.add_video_feedback("v1", "OS", 5, "good")
    assert fb.get_average_rating("v1") == 5.0
