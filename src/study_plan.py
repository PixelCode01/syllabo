"""Spread a syllabus's topics over the days left before an exam."""
import hashlib
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional, Tuple

from src.spaced_repetition import _ics_fold, _ics_text

Day = Tuple[date, str, List[str]]  # (day, kind, topics); kind is study, revision or exam


def build_plan(topics: List[str], start: date, exam: date, revision_days: int = 2) -> List[Day]:
    """Days from `start` up to and including `exam`.

    Topics keep their syllabus order. The last `revision_days` days before
    the exam are kept for revision, but never so many that no study day is
    left. Days with nothing new on them are left out.
    """
    if not topics:
        raise ValueError("the syllabus has no topics")
    available = (exam - start).days
    if available < 1:
        raise ValueError("the exam has to be at least one day after the start date")
    revision = max(0, min(revision_days, available - 1))
    study_days = available - revision

    plan: List[Day] = []
    if len(topics) <= study_days:
        # One topic a day, spaced out so the gaps are even.
        for i, topic in enumerate(topics):
            plan.append((start + timedelta(days=i * study_days // len(topics)), "study", [topic]))
    else:
        base, extra = divmod(len(topics), study_days)
        i = 0
        for d in range(study_days):
            count = base + (1 if d < extra else 0)
            plan.append((start + timedelta(days=d), "study", topics[i:i + count]))
            i += count

    for d in range(study_days, available):
        plan.append((start + timedelta(days=d), "revision", []))
    plan.append((exam, "exam", []))
    return plan


def plan_to_ics(plan: List[Day], title: str, now: Optional[datetime] = None) -> str:
    """The plan as an iCalendar file with one all-day event per day."""
    stamp = (now or datetime.now(timezone.utc)).strftime('%Y%m%dT%H%M%SZ')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//syllabo//study plan//EN', 'CALSCALE:GREGORIAN']
    for day, kind, topics in plan:
        if kind == "study":
            summary = "Study: " + "; ".join(topics)
        elif kind == "revision":
            summary = f"Revision: {title}"
        else:
            summary = f"Exam: {title}"
        uid = hashlib.sha1(f"{title}|{day.isoformat()}".encode('utf-8')).hexdigest()[:16]
        lines += [
            'BEGIN:VEVENT',
            f'UID:{uid}@syllabo-plan',
            f'DTSTAMP:{stamp}',
            f'DTSTART;VALUE=DATE:{day:%Y%m%d}',
            f'DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}',
            'SUMMARY:' + _ics_text(summary),
            'END:VEVENT',
        ]
    lines.append('END:VCALENDAR')
    return ''.join(_ics_fold(line) + '\r\n' for line in lines)
