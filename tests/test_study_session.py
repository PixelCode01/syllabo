from src.activity_log import ActivityLog
from src.study_session_manager import StudySessionManager


class FakeNotifications:
    def send_notification(self, *args, **kwargs):
        return True


def make(path):
    manager = StudySessionManager(spaced_repetition=object(), state_file=str(path),
                                  activity=ActivityLog(str(path.parent / "activity.jsonl")))
    manager.notifications = FakeNotifications()
    manager._schedule_break_end_notification = lambda minutes: None
    return manager


def test_session_survives_between_runs(tmp_path):
    state = tmp_path / "current_session.json"
    make(state).start_study_session("Graphs", 30)
    assert state.exists()

    second = make(state)
    assert second.current_session.topic == "Graphs"
    assert second.take_break("short")

    third = make(state)
    assert third.current_session.breaks_taken == 1
    summary = third.end_session(notes="done")
    assert summary["topic"] == "Graphs" and summary["breaks_taken"] == 1
    assert not state.exists()
    assert make(state).current_session is None
    logged = ActivityLog(str(tmp_path / "activity.jsonl")).entries("session")
    assert [(e["topic"], e["status"]) for e in logged] == [("Graphs", "completed")]


def test_corrupt_state_is_ignored(tmp_path):
    state = tmp_path / "current_session.json"
    state.write_text("{not json")
    assert make(state).current_session is None
