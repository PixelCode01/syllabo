"""Render a generated quiz as Markdown with an answer key at the end."""
from typing import Dict, List


def _correct_text(question: Dict) -> str:
    answer = question.get('correct_answer')
    options = question.get('options') or []
    kind = question.get('type', 'multiple_choice')
    if kind == 'multiple_choice' and options:
        if isinstance(answer, int) and 0 <= answer < len(options):
            return f"option {answer + 1}: {options[answer]}"
        if isinstance(answer, str) and answer in options:
            return f"option {options.index(answer) + 1}: {answer}"
    if kind == 'true_false':
        return "True" if answer else "False"
    return str(answer if answer is not None else '')


def quiz_to_markdown(quiz: Dict) -> str:
    questions: List[Dict] = quiz.get('questions') or []
    lines = [f"# {quiz.get('title') or 'Quiz'}", ""]
    for number, question in enumerate(questions, 1):
        lines.append(f"**{number}.** {question.get('question', '').strip()}")
        lines.append("")
        kind = question.get('type', 'multiple_choice')
        if kind == 'multiple_choice':
            for index, option in enumerate(question.get('options') or [], 1):
                lines.append(f"   {index}. {option}")
            lines.append("")
        elif kind == 'true_false':
            lines.extend(["   True / False", ""])
    lines.extend(["## Answers", ""])
    for number, question in enumerate(questions, 1):
        line = f"{number}. {_correct_text(question)}"
        if question.get('explanation'):
            line += f" ({question['explanation']})"
        lines.append(line)
    return "\n".join(lines) + "\n"
