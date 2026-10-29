import pytest

from src.setup_manager import SetupManager


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.delenv('SYLLABO_SKIP_SETUP', raising=False)
    return SetupManager()


def test_runs_on_first_interactive_start(manager):
    assert manager.should_run_setup([], interactive=True)
    assert manager.should_run_setup(['progress'], interactive=True)


def test_skipped_without_a_terminal(manager):
    assert not manager.should_run_setup(['history'], interactive=False)


def test_skipped_for_help(manager):
    assert not manager.should_run_setup(['review', '--help'], interactive=True)


def test_skipped_when_key_or_flag_is_set(manager, monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY', 'abc')
    assert not manager.should_run_setup([], interactive=True)
    monkeypatch.delenv('GEMINI_API_KEY')
    monkeypatch.setenv('SYLLABO_SKIP_SETUP', '1')
    assert not manager.should_run_setup([], interactive=True)


def test_skipped_after_setup(manager):
    manager.mark_setup_complete()
    assert not manager.should_run_setup([], interactive=True)
