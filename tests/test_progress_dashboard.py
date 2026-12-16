from datetime import date, datetime, timedelta

from src.activity_log import ActivityLog
from src.progress_dashboard import ProgressDashboard, streaks
from src.spaced_repetition import SpacedRepetitionEngine


def test_streaks():
    today = date(2026, 3, 10)
    days = [date(2026, 3, d) for d in (1, 2, 3, 4, 8, 9)]
    assert streaks(days, today) == (2, 4)          # yesterday still counts
    assert streaks(days + [today], today) == (3, 4)
    assert streaks([date(2026, 3, 1)], today) == (0, 1)
    assert streaks([], today) == (0, 0)


def test_summary_counts_real_activity(tmp_path):
    engine = SpacedRepetitionEngine(data_file=str(tmp_path / "sr.json"))
    engine.add_topic("Paging")
    engine.add_topic("Deadlocks")
    engine.mark_review("paging", True)
    log = ActivityLog(str(tmp_path / "activity.jsonl"))
    log.add("quiz", title="OS quiz", score=3, answered=4, percentage=75.0)
    log.add("quiz", title="OS quiz", score=4, answered=4, percentage=100.0)
    log.add("session", topic="Deadlocks", minutes=25, status="completed")

    s = ProgressDashboard(spaced_repetition=engine, activity=log).get_progress_summary()
    assert s["topics_studied"] == 2
    assert s["quizzes_taken"] == 2 and s["average_score"] == 87.5
    assert s["study_sessions"] == 1 and s["study_minutes"] == 25
    assert s["current_streak"] == 1
    assert s["this_week"] == {"quizzes": 2, "sessions": 1, "minutes": 25, "reviews": 1}
    assert {a["description"] for a in s["recent_activity"]} == {
        "Quiz: OS quiz, 3/4 (75%)", "Quiz: OS quiz, 4/4 (100%)",
        "Studied Deadlocks for 25 min", "Reviewed Paging (right)"}


def test_empty_and_damaged_log(tmp_path):
    path = tmp_path / "activity.jsonl"
    path.write_text('{"kind": "quiz", "date": "2026-01-01T10:00:00", "title": "Q", "score": 1, "answered": 1, "percentage": 100}\n{"kind": "qu')
    engine = SpacedRepetitionEngine(data_file=str(tmp_path / "sr.json"))
    s = ProgressDashboard(spaced_repetition=engine, activity=ActivityLog(str(path))).get_progress_summary(
        now=datetime(2026, 1, 20))
    assert s["quizzes_taken"] == 1 and s["current_streak"] == 0 and s["longest_streak"] == 1
    assert s["this_week"]["quizzes"] == 0
