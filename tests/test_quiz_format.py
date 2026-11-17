import logging

from src.logger import SyllaboLogger
from src.quiz_format import quiz_to_markdown


QUIZ = {
    'title': 'Graphs',
    'questions': [
        {'type': 'multiple_choice', 'question': 'BFS uses a _____.', 'options': ['stack', 'queue'],
         'correct_answer': 1, 'explanation': 'Level by level.'},
        {'type': 'multiple_choice', 'question': 'DFS uses a _____.', 'options': ['stack', 'queue'],
         'correct_answer': 'stack'},
        {'type': 'true_false', 'question': 'A tree has cycles.', 'correct_answer': False},
        {'type': 'short_answer', 'question': 'Name a shortest-path algorithm.', 'correct_answer': 'Dijkstra'},
    ],
}


def test_questions_come_before_the_answer_key():
    text = quiz_to_markdown(QUIZ)
    questions, answers = text.split('## Answers')
    assert text.startswith('# Graphs')
    assert '**1.** BFS uses a _____.' in questions and '   2. queue' in questions
    assert 'True / False' in questions
    assert 'Dijkstra' not in questions
    assert '1. option 2: queue (Level by level.)' in answers
    assert '2. option 1: stack' in answers
    assert '3. False' in answers
    assert '4. Dijkstra' in answers


def test_logger_is_quiet_by_default(monkeypatch):
    monkeypatch.delenv('SYLLABO_LOG_LEVEL', raising=False)
    assert SyllaboLogger('quiet-test').logger.level == logging.WARNING
    monkeypatch.setenv('SYLLABO_LOG_LEVEL', 'info')
    assert SyllaboLogger('loud-test').logger.level == logging.INFO
