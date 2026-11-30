import json
from datetime import datetime

from src.activity_log import ActivityLog
from src.goals_manager import GoalsManager, measure, period_start
from src.spaced_repetition import SpacedRepetitionEngine


def write_log(path, entries):
    path.write_text("".join(json.dumps(e) + "\n" for e in entries))


def test_period_start():
    now = datetime(2026, 3, 12, 15, 30)          # a Thursday
    made = datetime(2026, 2, 1, 9, 0)
    assert period_start("daily", made, now) == datetime(2026, 3, 12)
    assert period_start("weekly", made, now) == datetime(2026, 3, 9)
    assert period_start("monthly", made, now) == datetime(2026, 3, 1)
    assert period_start("milestone", made, now) == made


def test_measure_units():
    events = [
        {"kind": "session", "topic": "Paging", "minutes": 50, "date": "2026-03-12T10:00:00"},
        {"kind": "session", "topic": "paging", "minutes": 25, "date": "2026-03-11T10:00:00"},
        {"kind": "review", "topic": "Deadlocks", "date": "2026-03-11T11:00:00"},
        {"kind": "quiz", "percentage": 60, "date": "2026-03-12T12:00:00"},
        {"kind": "quiz", "percentage": 90, "date": "2026-03-12T13:00:00"},
    ]
    assert measure("minutes", events) == 75
    assert measure("Hours", events) == 1
    assert measure("topics", events) == 2
    assert measure("quizzes", events) == 2
    assert measure("sessions", events) == 2
    assert measure("reviews", events) == 1
    assert measure("days", events) == 2
    assert measure("percent", events) == 75
    assert measure("pages", events) is None


def test_goals_follow_activity(tmp_path):
    log_path = tmp_path / "activity.jsonl"
    engine = SpacedRepetitionEngine(data_file=str(tmp_path / "sr.json"))
    goals = GoalsManager(activity=ActivityLog(str(log_path)), spaced_repetition=engine,
                         goals_file=str(tmp_path / "goals.json"))
    daily = goals.create_goal("Study", "", "daily", 30, "minutes")
    weekly = goals.create_goal("Cover topics", "", "weekly", 2, "topics")
    manual = goals.create_goal("Read chapters", "", "weekly", 3, "chapters")
    goals.update_goal_progress(manual, 1)

    now = datetime.now()
    write_log(log_path, [
        {"kind": "session", "topic": "Paging", "minutes": 20, "date": now.isoformat(timespec="seconds")},
        {"kind": "session", "topic": "Paging", "minutes": 15, "date": now.isoformat(timespec="seconds")},
    ])
    engine.add_topic("Deadlocks")
    engine.mark_review("Deadlocks", True)

    by_id = {g.id: g for g in goals.get_all_goals()}
    assert (by_id[daily].current_value, by_id[daily].completed) == (35, True)
    assert (by_id[weekly].current_value, by_id[weekly].completed) == (2, True)
    assert by_id[manual].current_value == 1 and not by_id[manual].completed
    assert len(by_id) == 3

    reloaded = GoalsManager(goals_file=str(tmp_path / "goals.json"))
    assert reloaded.goals[daily].current_value == 35
    assert goals.delete_goal(manual) and manual not in GoalsManager(goals_file=str(tmp_path / "goals.json")).goals
