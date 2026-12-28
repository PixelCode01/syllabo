from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from .activity_log import ActivityLog, review_entries
from .spaced_repetition import SpacedRepetitionEngine


def streaks(days, today: date):
    """(current, longest) runs of consecutive study days.

    The current streak still counts if the last study day was yesterday,
    since today isn't over yet.
    """
    days = sorted(set(days))
    longest = run = 0
    prev = None
    for d in days:
        run = run + 1 if prev is not None and d - prev == timedelta(days=1) else 1
        longest = max(longest, run)
        prev = d
    current = run if days and days[-1] >= today - timedelta(days=1) else 0
    return current, longest


class ProgressDashboard:
    """Numbers for the progress screen, from the review schedule and the activity log."""

    def __init__(self, db=None, spaced_repetition: SpacedRepetitionEngine = None,
                 activity: Optional[ActivityLog] = None):
        self.spaced_repetition = spaced_repetition or SpacedRepetitionEngine()
        self.activity = activity or ActivityLog()

    def get_progress_summary(self, now: Optional[datetime] = None) -> Dict:
        now = now or datetime.now()
        today = now.date()
        week_ago = now - timedelta(days=7)

        quizzes = self.activity.entries("quiz")
        sessions = self.activity.entries("session")
        reviews = review_entries(self.spaced_repetition)

        def when(e):
            return datetime.fromisoformat(e["date"])

        valid_reviews = []
        for e in reviews:
            try:
                when(e)
            except (KeyError, ValueError, TypeError):
                continue
            valid_reviews.append(e)
        reviews = valid_reviews

        studied = {e["topic"].lower() for e in reviews + sessions if e.get("topic")}
        scores = [e["percentage"] for e in quizzes if isinstance(e.get("percentage"), (int, float))]
        current, longest = streaks((when(e).date() for e in quizzes + sessions + reviews), today)

        recent = []
        for e in quizzes:
            title = e.get('title') or 'Quiz'
            if not title.lower().startswith('quiz'):
                title = f"Quiz: {title}"
            pct = e.get('percentage')
            pct_text = f" ({pct:.0f}%)" if isinstance(pct, (int, float)) else ""
            recent.append((when(e), f"{title}, {e.get('score', 0)}/{e.get('answered', 0)}{pct_text}"))
        for e in sessions:
            recent.append((when(e), f"Studied {e.get('topic', 'Unknown')} for {e.get('minutes') or 0} min"))
        for e in reviews:
            recent.append((when(e), f"Reviewed {e.get('topic', 'Unknown')} ({'right' if e.get('success') else 'wrong'})"))
        recent.sort(key=lambda r: r[0], reverse=True)

        return {
            'topics_studied': len(studied),
            'quizzes_taken': len(quizzes),
            'average_score': sum(scores) / len(scores) if scores else 0.0,
            'study_sessions': len(sessions),
            'study_minutes': sum(e.get('minutes') or 0 for e in sessions),
            'current_streak': current,
            'longest_streak': longest,
            'this_week': {
                'quizzes': sum(1 for e in quizzes if when(e) >= week_ago),
                'sessions': sum(1 for e in sessions if when(e) >= week_ago),
                'minutes': sum(e.get('minutes') or 0 for e in sessions if when(e) >= week_ago),
                'reviews': sum(1 for e in reviews if when(e) >= week_ago),
            },
            'reviews_due': len(self.spaced_repetition.get_due_topics()),
            'recent_activity': [
                {'date': d.strftime('%Y-%m-%d %H:%M'), 'description': text} for d, text in recent[:5]
            ],
        }
