from typing import Dict, List, Optional
import json
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from .activity_log import ActivityLog, review_entries
from .database import SyllaboDatabase
from .logger import SyllaboLogger

# What a goal's unit counts. Goals with any other unit are updated by hand.
UNITS = {
    'minutes': 'minutes', 'minute': 'minutes', 'min': 'minutes', 'mins': 'minutes',
    'hours': 'hours', 'hour': 'hours', 'hrs': 'hours', 'h': 'hours',
    'topics': 'topics', 'topic': 'topics',
    'quizzes': 'quizzes', 'quiz': 'quizzes',
    'sessions': 'sessions', 'session': 'sessions',
    'reviews': 'reviews', 'review': 'reviews',
    'days': 'days', 'day': 'days',
    'percent': 'percent', '%': 'percent',
}


def period_start(goal_type: str, created_at: datetime, now: datetime) -> datetime:
    """Start of the period a goal is counted over: today, this week (from
    Monday), this month, or since the goal was made."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if goal_type == 'daily':
        return midnight
    if goal_type == 'weekly':
        return midnight - timedelta(days=now.weekday())
    if goal_type == 'monthly':
        return midnight.replace(day=1)
    return created_at


def measure(unit: str, events: List[Dict]) -> Optional[int]:
    """The goal's current value from the study events in its period."""
    kind = UNITS.get((unit or '').strip().lower())
    sessions = [e for e in events if e['kind'] == 'session']
    quizzes = [e for e in events if e['kind'] == 'quiz']
    if kind == 'minutes':
        return sum(e.get('minutes') or 0 for e in sessions)
    if kind == 'hours':
        return sum(e.get('minutes') or 0 for e in sessions) // 60
    if kind == 'topics':
        return len({e['topic'].lower() for e in events
                    if e['kind'] in ('session', 'review') and e.get('topic')})
    if kind == 'quizzes':
        return len(quizzes)
    if kind == 'sessions':
        return len(sessions)
    if kind == 'reviews':
        return sum(1 for e in events if e['kind'] == 'review')
    if kind == 'days':
        return len({e['date'][:10] for e in events})
    if kind == 'percent':
        scores = [e['percentage'] for e in quizzes if isinstance(e.get('percentage'), (int, float))]
        return round(sum(scores) / len(scores)) if scores else 0
    return None

@dataclass
class StudyGoal:
    """Represents a study goal or milestone"""
    id: str
    title: str
    description: str
    goal_type: str  # daily, weekly, monthly, milestone
    target_value: int
    current_value: int
    unit: str  # minutes, topics, quizzes, etc.
    deadline: str
    created_at: str
    completed: bool = False
    completed_at: Optional[str] = None

class GoalsManager:
    """Manage study goals and milestones"""
    
    def __init__(self, db: SyllaboDatabase = None, activity: Optional[ActivityLog] = None,
                 spaced_repetition=None, goals_file: str = "data/study_goals.json"):
        self.db = db
        self.activity = activity
        self.spaced_repetition = spaced_repetition
        self.logger = SyllaboLogger("goals_manager")
        self.goals_file = goals_file
        self.goals = self._load_goals()
    
    def _load_goals(self) -> Dict[str, StudyGoal]:
        """Load goals from file"""
        try:
            # Create data directory if it doesn't exist
            import os
            directory = os.path.dirname(self.goals_file)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(self.goals_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {
                    goal_id: StudyGoal(**goal_data) 
                    for goal_id, goal_data in data.items()
                }
        except (FileNotFoundError, UnicodeDecodeError, json.JSONDecodeError, TypeError):
            # If file doesn't exist or has encoding issues, start fresh
            return {}
    
    def _save_goals(self):
        """Save goals to file"""
        import os
        directory = os.path.dirname(self.goals_file)
        if directory:
            os.makedirs(directory, exist_ok=True)
        data = {goal_id: asdict(goal) for goal_id, goal in self.goals.items()}
        with open(self.goals_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def create_goal(self, title: str, description: str, goal_type: str,
                   target_value: int, unit: str, days_to_complete: int = 30) -> str:
        """Create a new study goal"""
        goal_id = base = f"goal_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        n = 2
        while goal_id in self.goals:
            goal_id, n = f"{base}_{n}", n + 1
        deadline = (datetime.now() + timedelta(days=days_to_complete)).isoformat()
        
        goal = StudyGoal(
            id=goal_id,
            title=title,
            description=description,
            goal_type=goal_type,
            target_value=target_value,
            current_value=0,
            unit=unit,
            deadline=deadline,
            created_at=datetime.now().isoformat()
        )
        
        self.goals[goal_id] = goal
        self._save_goals()
        
        self.logger.info(f"Created goal: {title}")
        return goal_id
    
    def update_goal_progress(self, goal_id: str, progress_increment: int) -> bool:
        """Update progress on a goal"""
        if goal_id not in self.goals:
            return False
        
        goal = self.goals[goal_id]
        goal.current_value += progress_increment
        
        if goal.current_value >= goal.target_value and not goal.completed:
            goal.completed = True
            goal.completed_at = datetime.now().isoformat()
            self.logger.info(f"Goal completed: {goal.title}")
        
        self._save_goals()
        return True
    
    def refresh(self, now: Optional[datetime] = None) -> None:
        """Recount goals from the activity log and review history."""
        if self.activity is None:
            return
        now = now or datetime.now()
        events = self.activity.entries()
        if self.spaced_repetition is not None:
            events += review_entries(self.spaced_repetition)
        changed = False
        for goal in self.goals.values():
            start = period_start(goal.goal_type, datetime.fromisoformat(goal.created_at), now)
            in_period = [e for e in events if start <= datetime.fromisoformat(e['date']) <= now]
            value = measure(goal.unit, in_period)
            if value is None:
                continue
            done = value >= goal.target_value
            if (value, done) != (goal.current_value, goal.completed):
                goal.current_value = value
                if done and not goal.completed:
                    goal.completed_at = now.isoformat()
                elif not done:
                    goal.completed_at = None
                goal.completed = done
                changed = True
        if changed:
            self._save_goals()

    def delete_goal(self, goal_id: str) -> bool:
        if self.goals.pop(goal_id, None) is None:
            return False
        self._save_goals()
        return True

    def get_active_goals(self) -> List[StudyGoal]:
        """Get all active (non-completed) goals"""
        return [goal for goal in self.goals.values() if not goal.completed]
    
    def get_completed_goals(self) -> List[StudyGoal]:
        """Get all completed goals"""
        return [goal for goal in self.goals.values() if goal.completed]
    
    def get_goals_by_type(self, goal_type: str) -> List[StudyGoal]:
        """Get goals by type"""
        return [goal for goal in self.goals.values() if goal.goal_type == goal_type]
    
    def suggest_goals(self, user_level: str = "beginner") -> List[Dict]:
        """Suggest appropriate goals based on user level"""
        suggestions = {
            "beginner": [
                {"title": "Study 15 minutes daily", "type": "daily", "target": 15, "unit": "minutes"},
                {"title": "Complete 1 topic this week", "type": "weekly", "target": 1, "unit": "topics"},
                {"title": "Take 2 quizzes this week", "type": "weekly", "target": 2, "unit": "quizzes"}
            ],
            "intermediate": [
                {"title": "Study 30 minutes daily", "type": "daily", "target": 30, "unit": "minutes"},
                {"title": "Complete 3 topics this week", "type": "weekly", "target": 3, "unit": "topics"},
                {"title": "Maintain 7-day study streak", "type": "milestone", "target": 7, "unit": "days"}
            ],
            "advanced": [
                {"title": "Study 60 minutes daily", "type": "daily", "target": 60, "unit": "minutes"},
                {"title": "Complete 5 topics this week", "type": "weekly", "target": 5, "unit": "topics"},
                {"title": "Achieve 90% quiz average", "type": "milestone", "target": 90, "unit": "percent"}
            ]
        }
        
        return suggestions.get(user_level, suggestions["beginner"])
    
    def get_goal_summary(self) -> Dict:
        """Get summary of all goals"""
        active_goals = self.get_active_goals()
        completed_goals = self.get_completed_goals()
        
        return {
            "total_goals": len(self.goals),
            "active_goals": len(active_goals),
            "completed_goals": len(completed_goals),
            "completion_rate": len(completed_goals) / len(self.goals) if self.goals else 0,
            "recent_completions": [
                goal.title for goal in completed_goals 
                if goal.completed_at and 
                datetime.fromisoformat(goal.completed_at) > datetime.now() - timedelta(days=7)
            ]
        }
    
    def get_all_goals(self) -> List[StudyGoal]:
        """Get all goals (active and completed)"""
        self.refresh()
        return list(self.goals.values())