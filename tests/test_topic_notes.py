import os
import tempfile
import unittest

from src.cloze import make_cloze_questions
from src.topic_notes import TopicNotes


class TopicNotesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.notes = TopicNotes(os.path.join(self.tmp.name, "data", "notes.json"))

    def test_topics_match_without_case_or_extra_spaces(self):
        self.assertEqual(self.notes.add("Page tables", "first"), 1)
        self.assertEqual(self.notes.add("  page   TABLES ", "second"), 2)
        self.assertEqual([n["text"] for n in self.notes.get("PAGE TABLES")], ["first", "second"])
        self.assertEqual(self.notes.topics()[0]["topic"], "Page tables")
        self.assertEqual(self.notes.text("page tables"), "first\n\nsecond")

    def test_empty_note_is_refused(self):
        with self.assertRaises(ValueError):
            self.notes.add("Graphs", "   ")

    def test_delete_one_then_all(self):
        self.notes.add("Graphs", "a")
        self.notes.add("Graphs", "b")
        self.assertFalse(self.notes.delete("Graphs", 3))
        self.assertTrue(self.notes.delete("Graphs", 1))
        self.assertEqual([n["text"] for n in self.notes.get("graphs")], ["b"])
        self.assertTrue(self.notes.delete("Graphs"))
        self.assertEqual(self.notes.topics(), [])
        self.assertFalse(self.notes.delete("Graphs"))

    def test_markdown_export(self):
        self.notes.add("Trees", "Heaps are trees.")
        self.notes.add("Graphs", "BFS uses a queue.")
        self.assertEqual(self.notes.to_markdown(), "## Graphs\n\nBFS uses a queue.\n\n## Trees\n\nHeaps are trees.\n")
        self.assertEqual(self.notes.to_markdown("trees"), "## Trees\n\nHeaps are trees.\n")

    def test_corrupt_file_reads_as_empty(self):
        os.makedirs(os.path.dirname(self.notes.path))
        with open(self.notes.path, "w") as f:
            f.write("{nope")
        self.assertEqual(self.notes.topics(), [])
        self.notes.add("Graphs", "ok")
        self.assertEqual(len(self.notes.get("Graphs")), 1)


class ShortNotesClozeTests(unittest.TestCase):
    NOTES = ("A page table maps virtual page numbers to physical frame numbers. "
             "The TLB is a small cache of recent translations. A TLB miss forces a page table walk. "
             "Page size of 4 KB means a 12 bit offset.")

    def test_a_few_lines_of_notes_are_enough(self):
        questions = make_cloze_questions(self.NOTES, 5)
        self.assertGreaterEqual(len(questions), 3)
        answers = [q["options"][q["correct_answer"]] for q in questions]
        self.assertEqual(len(answers), len(set(a.lower() for a in answers)))  # each word asked once
        for q in questions:
            self.assertEqual(len(set(o.lower() for o in q["options"])), 4)


if __name__ == "__main__":
    unittest.main()
