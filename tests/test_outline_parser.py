import asyncio

from src.outline_parser import extract_outline
from src.syllabus_parser import SyllabusParser


def names(text):
    return [t['name'] for t in extract_outline(text)]


def test_units_and_weeks():
    text = "Unit 1: Introduction to DBMS\nUNIT II - ER Model\nWeek 3. SQL\nModule 4 Transactions"
    assert names(text) == ['Introduction to DBMS', 'ER Model', 'SQL', 'Transactions']


def test_bullets_become_subtopics_of_headings():
    text = "Week 1: Python Fundamentals\n- Variables\n- Functions\nWeek 2: Data\n* Cleaning\n1. Scaling"
    outline = extract_outline(text)
    assert [(t['name'], t['subtopics']) for t in outline] == [
        ('Python Fundamentals', ['Variables', 'Functions']),
        ('Data', ['Cleaning', 'Scaling']),
    ]
    assert outline[0]['description'] == 'Variables, Functions'


def test_title_with_only_bullets():
    assert names("Computer Networks\n- OSI model\n- Routing\n- TCP and UDP") == ['OSI model', 'Routing', 'TCP and UDP']


def test_comma_separated_line():
    assert names("Operating Systems: scheduling, paging and deadlocks") == ['Scheduling', 'Paging', 'Deadlocks']


def test_plain_heading_before_bullets_and_skipped_labels():
    text = "Course: Networks\nPrerequisites:\n- Basic maths\nLayers\n- Physical\n- Link"
    assert names(text) == ['Layers']


def test_duplicates_and_empty_input():
    assert names("Unit 1: Graphs\nUnit 2: graphs") == ['Graphs']
    assert extract_outline("") == []


class NoKeyClient:
    use_gemini = False


def test_parser_uses_outline_without_a_key():
    topics = asyncio.run(SyllabusParser().extract_topics("Unit 1: Paging\nUnit 2: Deadlocks", NoKeyClient()))
    assert [t['name'] for t in topics] == ['Paging', 'Deadlocks']


def test_headings_pasted_on_one_line_are_split():
    topics = extract_outline("Unit 1: Arrays, linked lists. Unit 2: Trees, graphs Unit 3 - Hashing")
    assert [t["name"] for t in topics] == ["Arrays", "Linked lists", "Trees", "Graphs", "Hashing"]


def test_list_headings():
    topics = extract_outline(
        "Unit 1: Memory management: paging, segmentation and virtual memory\n"
        "Unit 2: Searching and sorting algorithms\n"
        "Unit 3: Sorting, searching\n- quicksort\n- binary search"
    )
    assert [(t["name"], t["subtopics"]) for t in topics] == [
        ("Memory management", ["Paging", "Segmentation", "Virtual memory"]),
        ("Searching and sorting algorithms", []),
        ("Sorting, searching", ["Quicksort", "Binary search"]),
    ]


def test_list_headings_stay_grouped_when_there_are_too_many():
    text = "\n".join(f"Unit {n}: Item {n}a, item {n}b, item {n}c" for n in range(1, 9))
    topics = extract_outline(text)
    assert len(topics) == 8
    assert topics[7]["name"] == "Item 8a, item 8b, item 8c"
    assert topics[7]["subtopics"] == ["Item 8a", "Item 8b", "Item 8c"]


def test_prose_mentioning_a_week_is_not_split():
    topics = extract_outline("Topics: recursion, sorting, searching\nWe meet every week in the lab.")
    assert [t["name"] for t in topics] == ["Recursion", "Sorting", "Searching"]


def test_label_lines_with_lists_are_not_topics():
    text = ("Unit 1: Transactions\nUnit 2: Indexing\n"
            "Textbook: Silberschatz, Database System Concepts\nPrerequisites: Data structures, discrete maths")
    assert names(text) == ["Transactions", "Indexing"]


def test_commas_in_brackets_dont_split():
    topics = extract_outline("Unit 1: Normalization (1NF, 2NF, BCNF), functional dependencies")
    assert [t['name'] for t in topics] == ["Normalization (1NF, 2NF, BCNF)", "Functional dependencies"]
