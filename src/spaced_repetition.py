import hashlib
import json
import math
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict, field, fields

@dataclass
class ReviewItem:
    """Represents a topic for spaced repetition review"""
    topic_name: str
    description: str
    last_review: str
    next_review: str
    interval_index: int
    review_count: int
    success_streak: int
    total_successes: int
    total_reviews: int
    created_at: str
    history: List[Dict] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'ReviewItem':
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

class SpacedRepetitionEngine:
    """Implements spaced repetition using the Leitner system"""
    
    # Intervals in days - based on cognitive science research
    INTERVALS = [1, 3, 5, 11, 25, 44, 88]
    HISTORY_LIMIT = 50
    
    def __init__(self, data_file: str = "data/spaced_repetition.json"):
        self.data_file = data_file
        self.items: Dict[str, ReviewItem] = {}
        self.load_data()
    
    def load_data(self):
        """Load review items from JSON file"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.items = {
                        name: ReviewItem.from_dict(item_data) 
                        for name, item_data in data.items()
                    }
            except Exception as e:
                print(f"Error loading spaced repetition data: {e}")
                self.items = {}
        else:
            self.items = {}
    
    def save_data(self):
        """Save review items to JSON file"""
        try:
            data = {name: item.to_dict() for name, item in self.items.items()}
            directory = os.path.dirname(self.data_file)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving spaced repetition data: {e}")
    
    def add_topic(self, topic_name: str, description: str = "") -> bool:
        """Add a new topic for spaced repetition"""
        # Ensure topic_name is not None or empty
        if topic_name is None or topic_name.strip() == "":
            print("Error: Cannot add topic with empty name")
            return False

        topic_name = topic_name.strip()
        if self.resolve(topic_name) is not None:
            return False
        
        try:
            now = datetime.now()
            # Calculate next review date using the first interval
            next_review = now + timedelta(days=self.INTERVALS[0])
            
            self.items[topic_name] = ReviewItem(
                topic_name=topic_name,
                description=description if description is not None else "",
                last_review="",
                next_review=next_review.isoformat(),
                interval_index=0,
                review_count=0,
                success_streak=0,
                total_successes=0,
                total_reviews=0,
                created_at=now.isoformat()
            )
            
            self.save_data()
            return True
        except Exception as e:
            print(f"Error adding topic: {e}")
            return False
    
    def resolve(self, topic_name: str) -> Optional[str]:
        """Find a topic by exact name, or by name ignoring case."""
        if topic_name in self.items:
            return topic_name
        wanted = (topic_name or "").strip().casefold()
        matches = [name for name in self.items if name.strip().casefold() == wanted]
        return matches[0] if len(matches) == 1 else None

    def mark_review(self, topic_name: str, success: bool) -> bool:
        """Mark a topic as reviewed with success/failure"""
        topic_name = self.resolve(topic_name)
        if topic_name is None:
            return False
        
        item = self.items[topic_name]
        now = datetime.now()
        
        item.last_review = now.isoformat()
        item.review_count += 1
        item.total_reviews += 1
        
        if success:
            item.total_successes += 1
            item.success_streak += 1
            
            # Move to next interval if not at maximum
            if item.interval_index < len(self.INTERVALS) - 1:
                item.interval_index += 1
        else:
            item.success_streak = 0
            
            # Move back one interval on failure, but not below 0
            item.interval_index = max(0, item.interval_index - 1)
        
        interval_days = self.INTERVALS[item.interval_index]
        item.next_review = (now + timedelta(days=interval_days)).isoformat()
        item.history.append({
            'date': item.last_review,
            'success': bool(success),
            'interval_after': interval_days,
        })
        del item.history[:-self.HISTORY_LIMIT]
        
        self.save_data()
        return True
    
    def get_due_topics(self) -> List[ReviewItem]:
        """Get topics that are due for review"""
        now = datetime.now()
        due_items = []
        
        for item in self.items.values():
            next_review = datetime.fromisoformat(item.next_review)
            if next_review <= now:
                due_items.append(item)
        
        # Sort by next review date (most overdue first)
        due_items.sort(key=lambda x: datetime.fromisoformat(x.next_review))
        return due_items
    
    def get_upcoming_topics(self, days_ahead: int = 7) -> List[ReviewItem]:
        """Get topics due within the next N days"""
        now = datetime.now()
        cutoff = now + timedelta(days=days_ahead)
        upcoming = []
        
        for item in self.items.values():
            next_review = datetime.fromisoformat(item.next_review)
            if now < next_review <= cutoff:
                upcoming.append(item)
        
        upcoming.sort(key=lambda x: datetime.fromisoformat(x.next_review))
        return upcoming
    
    def get_topic_stats(self, topic_name: str) -> Optional[Dict]:
        """Get statistics for a specific topic"""
        topic_name = self.resolve(topic_name)
        if topic_name is None:
            return None
        
        item = self.items[topic_name]
        success_rate = (item.total_successes / item.total_reviews * 100) if item.total_reviews > 0 else 0
        
        next_review = datetime.fromisoformat(item.next_review)
        # Round up: something due in 23 hours is "1 day" away, not "due now".
        # timedelta.days floors, which made every freshly added topic show as due.
        seconds_left = (next_review - datetime.now()).total_seconds()
        days_until_review = 0 if seconds_left <= 0 else math.ceil(seconds_left / 86400)

        return {
            'topic_name': item.topic_name,
            'description': item.description,
            'success_rate': round(success_rate, 1),
            'success_streak': item.success_streak,
            'total_reviews': item.total_reviews,
            'current_interval': self.INTERVALS[item.interval_index],
            'days_until_review': days_until_review,
            'next_review_date': next_review.strftime('%Y-%m-%d'),
            'mastery_level': self._get_mastery_level(item)
        }
    
    def _get_mastery_level(self, item: ReviewItem) -> str:
        """Determine mastery level based on interval and success rate"""
        success_rate = (item.total_successes / item.total_reviews * 100) if item.total_reviews > 0 else 0
        
        if item.interval_index >= 5 and success_rate >= 80:
            return "Mastered"
        elif item.interval_index >= 3 and success_rate >= 70:
            return "Advanced"
        elif item.interval_index >= 2 and success_rate >= 60:
            return "Intermediate"
        elif item.interval_index >= 1:
            return "Beginner"
        else:
            return "Learning"
    
    def get_all_topics(self) -> List[Dict]:
        """Get all topics with their statistics"""
        topics = []
        for name in self.items.keys():
            stats = self.get_topic_stats(name)
            if stats is not None:
                topics.append(stats)
        return topics
    
    def remove_topic(self, topic_name: str) -> bool:
        """Remove a topic from spaced repetition"""
        topic_name = self.resolve(topic_name)
        if topic_name is not None:
            del self.items[topic_name]
            self.save_data()
            return True
        return False
    
    def get_review_history(self, topic_name: str, days: int = 30) -> List[Dict]:
        """Reviews of a topic in the last N days, newest first."""
        topic_name = self.resolve(topic_name)
        if topic_name is None:
            return []
        since = datetime.now() - timedelta(days=days)
        recent = [h for h in self.items[topic_name].history
                  if datetime.fromisoformat(h['date']) >= since]
        return list(reversed(recent))
    
    def get_learning_analytics(self) -> Dict:
        """Get learning analytics"""
        if not self.items:
            return {
                'total_study_time_estimated': 0,
                'retention_rate': 0,
                'learning_velocity': 0,
                'difficulty_distribution': {},
                'mastery_progression': [],
                'total_reviews': 0,
                'average_interval': 0
            }
        
        total_reviews = sum(item.total_reviews for item in self.items.values())
        total_successes = sum(item.total_successes for item in self.items.values())
        retention_rate = (total_successes / total_reviews * 100) if total_reviews > 0 else 0
        
        # Estimate study time (5 minutes per review on average)
        estimated_study_time = total_reviews * 5
        
        # Calculate learning velocity (topics mastered per week)
        mastered_count = len([item for item in self.items.values() if self._get_mastery_level(item) == "Mastered"])
        first_added = min(datetime.fromisoformat(item.created_at) for item in self.items.values())
        weeks_active = max(1.0, (datetime.now() - first_added).days / 7)
        learning_velocity = mastered_count / weeks_active
        
        # Difficulty distribution
        difficulty_dist = {}
        for item in self.items.values():
            mastery = self._get_mastery_level(item)
            difficulty_dist[mastery] = difficulty_dist.get(mastery, 0) + 1
        
        return {
            'total_study_time_estimated': estimated_study_time,
            'retention_rate': round(retention_rate, 1),
            'learning_velocity': round(learning_velocity, 2),
            'difficulty_distribution': difficulty_dist,
            'total_reviews': total_reviews,
            'average_interval': sum(self.INTERVALS[item.interval_index] for item in self.items.values()) / len(self.items) if self.items else 0
        }
    
    def export_progress_data(self) -> Dict:
        """Export all progress data for backup or analysis"""
        return {
            'export_date': datetime.now().isoformat(),
            'total_topics': len(self.items),
            'items': {name: item.to_dict() for name, item in self.items.items()},
            'analytics': self.get_learning_analytics(),
            'intervals_used': self.INTERVALS
        }
    
    def import_progress_data(self, data: Dict) -> bool:
        """Import progress data from backup"""
        try:
            if 'items' in data:
                imported_items = {}
                for name, item_data in data['items'].items():
                    imported_items[name] = ReviewItem.from_dict(item_data)
                
                self.items = imported_items
                self.save_data()
                return True
        except Exception as e:
            print(f"Error importing data: {e}")
            return False
        
        return False
    
    def get_study_summary(self) -> Dict:
        """Get overall study summary statistics"""
        if not self.items:
            return {
                'total_topics': 0,
                'due_now': 0,
                'due_today': 0,
                'mastered_topics': 0,
                'average_success_rate': 0
            }
        
        now = datetime.now()
        today_end = now.replace(hour=23, minute=59, second=59)
        
        due_now = len(self.get_due_topics())
        due_today = len([
            item for item in self.items.values()
            if datetime.fromisoformat(item.next_review) <= today_end
        ])
        
        mastered_topics = len([
            item for item in self.items.values()
            if self._get_mastery_level(item) == "Mastered"
        ])
        
        total_reviews = sum(item.total_reviews for item in self.items.values())
        total_successes = sum(item.total_successes for item in self.items.values())
        average_success_rate = (total_successes / total_reviews * 100) if total_reviews > 0 else 0
        
        return {
            'total_topics': len(self.items),
            'due_now': due_now,
            'due_today': due_today,
            'mastered_topics': mastered_topics,
            'average_success_rate': round(average_success_rate, 1)
        }
    
    def to_ics(self, now: Optional[datetime] = None) -> str:
        """The review schedule as an iCalendar file, one all-day event per topic.

        Overdue topics are put on today. Each event keeps the same UID across
        exports, so importing a newer file moves the events instead of
        adding copies.
        """
        now = now or datetime.now()
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//syllabo//review schedule//EN', 'CALSCALE:GREGORIAN']
        for item in sorted(self.items.values(), key=lambda i: i.next_review):
            day = max(datetime.fromisoformat(item.next_review).date(), now.date())
            uid = hashlib.sha1(item.topic_name.encode('utf-8')).hexdigest()[:16]
            description = item.description or ''
            if item.total_reviews:
                description = (description + '\n' if description else '') + (
                    f"{item.total_successes} of {item.total_reviews} reviews correct, "
                    f"next interval {self.INTERVALS[item.interval_index]} days")
            lines += [
                'BEGIN:VEVENT',
                f'UID:{uid}@syllabo',
                f'DTSTAMP:{stamp}',
                f'DTSTART;VALUE=DATE:{day:%Y%m%d}',
                f'DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}',
                'SUMMARY:' + _ics_text(f'Review: {item.topic_name}'),
            ]
            if description:
                lines.append('DESCRIPTION:' + _ics_text(description))
            lines.append('END:VEVENT')
        lines.append('END:VCALENDAR')
        return ''.join(_ics_fold(line) + '\r\n' for line in lines)

    def get_statistics(self, topic_name: Optional[str] = None) -> Dict:
        """Get statistics for a specific topic or overall statistics"""
        if topic_name:
            return self.get_topic_stats(topic_name) or {}
        else:
            return self.get_study_summary()

def _ics_text(value: str) -> str:
    return (value.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
            .replace('\r\n', '\\n').replace('\n', '\\n'))


def _ics_fold(line: str, limit: int = 75) -> str:
    """Split lines longer than 75 bytes, as RFC 5545 asks, without cutting a character."""
    out, current = [], ''
    for ch in line:
        if len((current + ch).encode('utf-8')) > limit:
            out.append(current)
            current = ' ' + ch
        else:
            current += ch
    out.append(current)
    return '\r\n'.join(out)
