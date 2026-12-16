import unittest
from datetime import date, datetime, timezone

from src.study_plan import build_plan, plan_to_ics


class StudyPlanTest(unittest.TestCase):
    def test_more_topics_than_days_are_split_in_order(self):
        topics = [f"T{i}" for i in range(7)]
        plan = build_plan(topics, date(2026, 5, 1), date(2026, 5, 6), revision_days=2)
        study = [p for p in plan if p[1] == "study"]
        self.assertEqual([len(p[2]) for p in study], [3, 2, 2])
        self.assertEqual([t for p in study for t in p[2]], topics)
        self.assertEqual([p[1] for p in plan[3:]], ["revision", "revision", "exam"])
        self.assertEqual(plan[-1][0], date(2026, 5, 6))

    def test_few_topics_are_spaced_out(self):
        plan = build_plan(["A", "B"], date(2026, 5, 1), date(2026, 5, 11), revision_days=0)
        self.assertEqual([(p[0].day, p[2]) for p in plan if p[1] == "study"], [(1, ["A"]), (6, ["B"])])

    def test_revision_never_takes_every_day(self):
        plan = build_plan(["A", "B"], date(2026, 5, 1), date(2026, 5, 3), revision_days=5)
        self.assertEqual([p[1] for p in plan], ["study", "revision", "exam"])
        self.assertEqual(plan[0][2], ["A", "B"])

    def test_exam_must_be_after_start(self):
        with self.assertRaises(ValueError):
            build_plan(["A"], date(2026, 5, 1), date(2026, 5, 1))
        with self.assertRaises(ValueError):
            build_plan([], date(2026, 5, 1), date(2026, 5, 9))

    def test_ics(self):
        plan = build_plan(["Sets, relations"], date(2026, 5, 1), date(2026, 5, 3), revision_days=1)
        ics = plan_to_ics(plan, "Maths", now=datetime(2026, 4, 1, tzinfo=timezone.utc))
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertIn("SUMMARY:Study: Sets\\, relations\r\n", ics)
        self.assertIn("SUMMARY:Revision: Maths\r\n", ics)
        self.assertIn("DTSTART;VALUE=DATE:20260503\r\nDTEND;VALUE=DATE:20260504\r\nSUMMARY:Exam: Maths", ics)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 3)


if __name__ == "__main__":
    unittest.main()
