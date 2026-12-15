from pathlib import Path

from src.syllabus_parser import SyllabusParser

SAMPLE = Path(__file__).with_name("test_syllabus.txt")


def topics_for(text):
    return SyllabusParser()._advanced_text_extraction(text)


def test_week_headings_keep_their_bullets():
    topics = topics_for(SAMPLE.read_text(encoding="utf-8"))

    assert [t["name"] for t in topics] == [
        "Python Fundamentals",
        "Data Preprocessing",
        "Supervised Learning",
    ]
    assert topics[2]["subtopics"] == [
        "Linear regression",
        "Classification algorithms",
        "Model evaluation metrics",
    ]


def test_course_metadata_is_not_a_topic():
    topics = topics_for("Course: Algorithms\nInstructor: Dr. Rao\n\nUnit 1: Graphs\n- BFS\n- DFS\n")
    assert [t["name"] for t in topics] == ["Graphs"]


def test_numbered_and_caps_headings():
    text = "DATA STRUCTURES\n- Arrays\n- Linked lists\n\n1. Sorting\n- Merge sort\n- Quick sort\n"
    topics = topics_for(text)
    assert topics == [
        {"name": "Data Structures", "subtopics": ["Arrays", "Linked lists"]},
        {"name": "Sorting", "subtopics": ["Merge sort", "Quick sort"]},
    ]


def test_plain_bullet_list_without_headings():
    topics = topics_for("- matrix basics\n- matrix multiplication\n- matrix inverse\n")
    assert len(topics) == 1
    assert topics[0]["subtopics"][0] == "matrix basics"


def test_keyword_fallback_matches_whole_words_only():
    names = [t["name"] for t in topics_for("I want to learn pandas and numpy")]
    assert "Pandas" in names and "NumPy" in names
    # "py" used to match inside "numpy"
    assert "Python Programming" not in names

    names = [t["name"] for t in topics_for("html and css")]
    assert "Machine Learning" not in names  # "ml" inside "html"


def test_empty_input_gets_a_placeholder_topic():
    assert topics_for("")[0]["name"] == "Course Content"
