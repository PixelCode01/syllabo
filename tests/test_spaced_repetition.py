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
