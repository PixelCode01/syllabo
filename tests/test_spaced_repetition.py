from datetime import datetime, timedelta

import pytest

from src.spaced_repetition import SpacedRepetitionEngine


@pytest.fixture
def engine(tmp_path):
    # nested dir on purpose: saving used to fail if data/ didn't exist yet
    return SpacedRepetitionEngine(data_file=str(tmp_path / "nested" / "sr.json"))


def days_until_review(engine, topic):
    next_review = datetime.fromisoformat(engine.items[topic].next_review)
    return round((next_review - datetime.now()) / timedelta(days=1))


def test_new_topic_is_due_tomorrow(engine):
    assert engine.add_topic("Recursion")
    assert days_until_review(engine, "Recursion") == 1
    assert not engine.add_topic("Recursion")  # no duplicates


def test_rejects_blank_topic(engine):
    assert not engine.add_topic("   ")


def test_success_moves_up_the_intervals(engine):
    engine.add_topic("Graphs")
    expected = SpacedRepetitionEngine.INTERVALS[1:]
    for interval in expected:
        engine.mark_review("Graphs", success=True)
        assert days_until_review(engine, "Graphs") == interval

    # stays on the last interval once it gets there
    engine.mark_review("Graphs", success=True)
    assert days_until_review(engine, "Graphs") == expected[-1]
    assert engine.items["Graphs"].success_streak == len(expected) + 1


def test_failure_drops_one_interval_and_resets_streak(engine):
    engine.add_topic("DP")
    engine.mark_review("DP", success=True)
    engine.mark_review("DP", success=True)
    engine.mark_review("DP", success=False)

    item = engine.items["DP"]
    assert item.interval_index == 1
    assert item.success_streak == 0
    assert item.total_reviews == 3 and item.total_successes == 2


def test_due_topics_sorted_most_overdue_first(engine):
    for name in ("a", "b", "c"):
        engine.add_topic(name)
    now = datetime.now()
    engine.items["a"].next_review = (now - timedelta(days=1)).isoformat()
    engine.items["b"].next_review = (now - timedelta(days=5)).isoformat()

    assert [i.topic_name for i in engine.get_due_topics()] == ["b", "a"]
    assert [i.topic_name for i in engine.get_upcoming_topics(days_ahead=2)] == ["c"]


def test_progress_survives_reload(engine):
    engine.add_topic("Trees", "binary trees and BSTs")
    engine.mark_review("Trees", success=True)

    reloaded = SpacedRepetitionEngine(data_file=engine.data_file)
    assert reloaded.items["Trees"].description == "binary trees and BSTs"
    assert reloaded.items["Trees"].interval_index == 1


def test_new_topic_is_not_shown_as_due(engine):
    engine.add_topic("Heaps")
    stats = engine.get_topic_stats("Heaps")
    assert stats["days_until_review"] == 1
    assert engine.get_due_topics() == []

    engine.items["Heaps"].next_review = (datetime.now() - timedelta(hours=1)).isoformat()
    assert engine.get_topic_stats("Heaps")["days_until_review"] == 0


def test_review_history_is_recorded(engine, tmp_path):
    engine.add_topic("Heaps")
    engine.mark_review("Heaps", success=True)
    engine.mark_review("Heaps", success=False)

    history = engine.get_review_history("Heaps")
    assert [h["success"] for h in history] == [False, True]  # newest first
    assert history[0]["interval_after"] == SpacedRepetitionEngine.INTERVALS[0]

    reloaded = SpacedRepetitionEngine(data_file=engine.data_file)
    assert reloaded.get_review_history("Heaps") == history


def test_old_data_without_history_still_loads(tmp_path):
    import json
    path = tmp_path / "sr.json"
    item = {
        "topic_name": "Tries", "description": "", "last_review": "", "next_review": datetime.now().isoformat(),
        "interval_index": 0, "review_count": 0, "success_streak": 0, "total_successes": 0,
        "total_reviews": 0, "created_at": datetime.now().isoformat(),
    }
    path.write_text(json.dumps({"Tries": item}))
    engine = SpacedRepetitionEngine(data_file=str(path))
    assert engine.get_review_history("Tries") == []
    assert engine.mark_review("Tries", success=True)


def test_topic_names_match_ignoring_case(engine):
    engine.add_topic("Binary Search")
    assert engine.mark_review("binary search", success=True)
    assert engine.items["Binary Search"].total_reviews == 1
    assert engine.get_topic_stats("BINARY SEARCH")["topic_name"] == "Binary Search"
    assert engine.remove_topic("binary SEARCH")
    assert engine.items == {}


def test_calendar_export(engine):
    engine.add_topic("Graphs, BFS; DFS", "Traversal\nand shortest paths")
    engine.add_topic("Heaps")
    engine.items["Heaps"].next_review = (datetime.now() - timedelta(days=3)).isoformat()  # overdue
    engine.mark_review("Graphs, BFS; DFS", success=True)

    ics = engine.to_ics()
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n")
    assert "\n" not in ics.replace("\r\n", "")
    assert all(len(line.encode()) <= 75 for line in ics.split("\r\n"))

    unfolded = ics.replace("\r\n ", "")
    events = unfolded.split("BEGIN:VEVENT")[1:]
    assert len(events) == 2
    today = datetime.now().strftime("%Y%m%d")
    in_three_days = (datetime.now() + timedelta(days=3)).strftime("%Y%m%d")
    heaps = next(e for e in events if "Review: Heaps" in e)
    graphs = next(e for e in events if "Graphs" in e)
    assert f"DTSTART;VALUE=DATE:{today}" in heaps  # overdue goes on today
    assert f"DTSTART;VALUE=DATE:{in_three_days}" in graphs
    assert "SUMMARY:Review: Graphs\\, BFS\; DFS" in graphs
    assert "DESCRIPTION:Traversal\\nand shortest paths\\n1 of 1 reviews correct" in graphs

    # same UID on the next export, so calendars update the event
    uid = [l for l in graphs.split("\r\n") if l.startswith("UID:")][0]
    assert uid in engine.to_ics().replace("\r\n ", "")
