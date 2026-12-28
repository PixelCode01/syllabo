#!/usr/bin/env python3
"""
Syllabo - AI-Powered Learning Assistant
Main entry point for all features

"""

import csv
import json
import os
import sys
import asyncio
from datetime import date, datetime, timedelta
from typing import Dict, List
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markup import escape
from rich.table import Table
from rich.rule import Rule
from rich.prompt import Prompt
from rich.text import Text
from rich.align import Align

load_dotenv()
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Import components
from src.database import SyllaboDatabase
from src.logger import SyllaboLogger
from src.ai_client import AIClient
from src.syllabus_parser import SyllabusParser
from src.quiz_generator import QuizGenerator
from src.progress_dashboard import ProgressDashboard
from src.activity_log import ActivityLog
from src.topic_notes import TopicNotes
from src.goals_manager import GoalsManager
from src.platform_integrator import PlatformIntegrator
from src.bookmark_manager import BookmarkManager
from src.study_session_manager import StudySessionManager
from src.spaced_repetition import SpacedRepetitionEngine
from src.notes_generator import NotesGenerator
from src.video_analyzer import VideoAnalyzer
from src.resource_finder import ResourceFinder
from src.youtube_client import YouTubeClient
from src.config_manager import ConfigManager
from src.resource_manager import ResourceManager
from src.persistent_quiz_manager import PersistentQuizManager
from src.topic_video_search import TopicVideoSearch

class SyllaboMain:
    """Main application class with all features"""
    
    def __init__(self):
        self.console = Console()
        self.logger = SyllaboLogger("main")
        
        self.db = SyllaboDatabase()
        self.ai_client = AIClient()
        self.syllabus_parser = SyllabusParser()
        
        self.spaced_repetition = SpacedRepetitionEngine()
        self.quiz_generator = QuizGenerator(self.ai_client, self.db)
        self.activity_log = ActivityLog()
        self.topic_notes = TopicNotes()
        self.progress_dashboard = ProgressDashboard(self.db, self.spaced_repetition, self.activity_log)
        self.goals_manager = GoalsManager(self.db, activity=self.activity_log, spaced_repetition=self.spaced_repetition)
        self.platform_integrator = PlatformIntegrator()
        self.bookmark_manager = BookmarkManager()
        self.study_session_manager = StudySessionManager(self.spaced_repetition, activity=self.activity_log)
        
        self.notes_generator = NotesGenerator(self.ai_client)
        self.youtube_client = YouTubeClient()
        self.video_analyzer = VideoAnalyzer(self.ai_client)
        self.resource_finder = ResourceFinder(self.ai_client)
        self.config_manager = ConfigManager()
        
        self.resource_manager = ResourceManager()
        self.persistent_quiz_manager = PersistentQuizManager(self.ai_client)
        self.topic_video_search = TopicVideoSearch()
    
    def print_banner(self):
        """Print application banner"""
        banner_text = Text()
        banner_text.append("SYLLABO", style="bold cyan")
        banner_text.append("\n")
        banner_text.append("Syllabus to study plan: topics, videos, quizzes and reviews", style="white")
        
        banner_panel = Panel(
            Align.center(banner_text),
            border_style="bright_cyan",
            padding=(1, 2),
            title="[bold bright_blue]Welcome[/bold bright_blue]",
            title_align="center"
        )
        
        self.console.print(banner_panel)
        self.console.print()
    
    def show_interactive_menu(self):
        """Show interactive main menu with all options"""
        self.console.print(Rule("[bold bright_cyan]Main Menu[/bold bright_cyan]", style="bright_cyan"))
        
        menu_options = [
            ("1", "analyze", "Analyze Syllabus", "Pull topics from a syllabus and find videos for each"),
            ("2", "quiz", "Interactive Quizzes", "Generate quizzes from topics, syllabus, or text"),
            ("3", "saved_quizzes", "Saved Quizzes", "View and retake your saved quizzes"),
            ("4", "progress", "Progress Dashboard", "View learning progress and analytics"),
            ("5", "goals", "Study Goals", "Manage learning goals and milestones"),
            ("6", "bookmarks", "Bookmarks", "Manage video bookmarks and notes"),
            ("7", "session", "Study Sessions", "Pomodoro timer and focus sessions"),
            ("8", "review", "Spaced Repetition", "Review topics using spaced repetition"),

            ("9", "saved_resources", "Saved Resources", "View and manage your saved learning resources"),
            ("10", "notes", "Generate Study Notes", "Create notes and questions from content"),
            ("11", "my_notes", "My Notes", "Your own notes per topic; quiz yourself on them"),
            ("12", "config", "Configuration", "Manage API keys and application settings"),
            ("13", "help", "Help", "Commands and usage"),
            ("0", "exit", "Exit", "Exit the application")
        ]
        
        menu_table = Table(
            show_header=True, 
            header_style="bold bright_magenta",
            border_style="bright_blue",
            title="[bold bright_white]Choose Your Action[/bold bright_white]",
            title_style="bold bright_white"
        )
        menu_table.add_column("Option", style="bright_cyan", width=8, justify="center")
        menu_table.add_column("Feature", style="bright_green", width=22)
        menu_table.add_column("Description", style="bright_white", width=45)
        
        for option, cmd, feature, desc in menu_options:
            menu_table.add_row(option, feature, desc)
        
        self.console.print(menu_table)
        self.console.print()
        
        return self._get_user_choice(menu_options)
    
    def _get_user_choice(self, menu_options):
        """Get user menu choice with validation"""
        valid_choices = [option[0] for option in menu_options]
        
        while True:
            try:
                choice = Prompt.ask(
                    "[bold bright_yellow]Select an option[/bold bright_yellow]",
                    choices=valid_choices,
                    default="1",
                    show_choices=False
                )
                
                for option, cmd, feature, desc in menu_options:
                    if choice == option:
                        self.console.print(f"[bright_green]Selected:[/bright_green] {feature}")
                        return cmd
                        
            except (KeyboardInterrupt, EOFError):
                # Ctrl+C, or input ran out (piped input): stop instead of asking forever
                self.console.print("\n[yellow]Operation cancelled[/yellow]")
                return "exit"
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")
                continue
    
    async def _handle_interactive_command(self, command):
        """Handle interactive command execution"""
        try:
            if command == 'analyze':
                await self._interactive_analyze()
            elif command == 'quiz':
                await self._interactive_quiz()
            elif command == 'saved_quizzes':
                await self._interactive_saved_quizzes()
            elif command == 'progress':
                await self._interactive_progress()
            elif command == 'goals':
                await self._interactive_goals()
            elif command == 'bookmarks':
                await self._interactive_bookmarks()
            elif command == 'session':
                await self._interactive_session()
            elif command == 'review':
                await self._interactive_review()
            elif command == 'resources':
                await self._interactive_resource_finder()
            elif command == 'saved_resources':
                await self._interactive_saved_resources()
            elif command == 'notes':
                await self._interactive_notes()
            elif command == 'my_notes':
                await self._interactive_my_notes()
            elif command == 'config':
                self._interactive_config()
            else:
                self.console.print(f"[yellow]Unknown command: {command}[/yellow]")
                
        except Exception as e:
            self.console.print(f"[red]Error executing command: {e}[/red]")
            self.logger.error(f"Interactive command error: {e}")

    
    async def _interactive_analyze(self):
        """Interactive syllabus analysis"""
        self.console.print(Rule("[bold bright_blue]Syllabus Analysis Setup[/bold bright_blue]"))
        
        input_choice = Prompt.ask(
            "[bright_yellow]How would you like to provide your syllabus?[/bright_yellow]",
            choices=["file", "text"],
            default="file"
        )
        
        if input_choice == "file":
            file_path = Prompt.ask("[bright_cyan]Enter syllabus file path[/bright_cyan]")
            if not file_path or not os.path.exists(file_path):
                self.console.print("[bright_red]File not found. Please check the path.[/bright_red]")
                return
            
            try:
                with self.console.status("[bright_cyan]Loading syllabus..."):
                    content = self.syllabus_parser.load_from_file(file_path)
                    title = os.path.basename(file_path)
                
                self.console.print(f"[bright_green]Loaded:[/bright_green] {title}")
                
                # Extract topics
                with self.console.status("[bright_cyan]Extracting topics with AI..."):
                    topics = await self.syllabus_parser.extract_topics(content, self.ai_client)
                
                if topics:
                    self.console.print(f"[bright_green]Found {len(topics)} topics[/bright_green]")
                    
                    topics_table = Table(title="Extracted Topics", border_style="bright_green")
                    topics_table.add_column("Topic", style="bright_cyan")
                    topics_table.add_column("Description", style="bright_white")
                    
                    for topic in topics[:5]:  # Show first 5
                        desc = topic.get('description', 'No description')
                        if len(desc) > 50:
                            desc = desc[:50] + "..."
                        topics_table.add_row(topic['name'], desc)
                    
                    if len(topics) > 5:
                        topics_table.add_row(f"... and {len(topics)-5} more", "[dim]Topics extracted[/dim]")
                    
                    self.console.print(topics_table)
                    
                    syllabus_id = self.db.save_syllabus(title, content)
                    self.db.save_topics(syllabus_id, topics)
                    self.console.print("[bright_green]Saved to database[/bright_green]")
                    
                    await self._comprehensive_analysis_workflow(topics, title)
                    
                else:
                    self.console.print("[bright_yellow]No topics found[/bright_yellow]")
                    
            except Exception as e:
                self.console.print(f"[bright_red]Error: {e}[/bright_red]")
        
        else:  # text input
            self.console.print("[bright_cyan]Enter your syllabus content (press Enter twice when done):[/bright_cyan]")
            
            lines = []
            empty_lines = 0
            
            while empty_lines < 2:
                try:
                    line = input()
                    if line.strip() == "":
                        empty_lines += 1
                    else:
                        empty_lines = 0
                    lines.append(line)
                except (KeyboardInterrupt, EOFError):
                    self.console.print("\n[yellow]Input cancelled[/yellow]")
                    return
            
            content = "\n".join(lines).strip()
            
            if not content:
                self.console.print("[bright_red]No content provided[/bright_red]")
                return
            
            try:
                title = Prompt.ask("[bright_cyan]Syllabus title/subject[/bright_cyan]", default="Custom Syllabus")
                
                with self.console.status("[bright_cyan]Extracting topics with AI..."):
                    topics = await self.syllabus_parser.extract_topics(content, self.ai_client)
                
                if topics:
                    self.console.print(f"[bright_green]Found {len(topics)} topics[/bright_green]")
                    
                    topics_table = Table(title="Extracted Topics", border_style="bright_green")
                    topics_table.add_column("Topic", style="bright_cyan")
                    topics_table.add_column("Description", style="bright_white")
                    
                    for topic in topics[:5]:  # Show first 5
                        desc = topic.get('description', 'No description')
                        if len(desc) > 50:
                            desc = desc[:50] + "..."
                        topics_table.add_row(topic['name'], desc)
                    
                    if len(topics) > 5:
                        topics_table.add_row(f"... and {len(topics)-5} more", "[dim]Topics extracted[/dim]")
                    
                    self.console.print(topics_table)
                    
                    syllabus_id = self.db.save_syllabus(title, content)
                    self.db.save_topics(syllabus_id, topics)
                    self.console.print("[bright_green]Saved to database[/bright_green]")
                    
                    await self._comprehensive_analysis_workflow(topics, title)
                else:
                    self.console.print("[bright_yellow]No topics found[/bright_yellow]")
                    
            except Exception as e:
                self.console.print(f"[bright_red]Error: {e}[/bright_red]")
    
    async def _interactive_quiz(self):
        """Interactive quiz generation and taking"""
        self.console.print(Rule("[bold bright_blue]Interactive Quizzes[/bold bright_blue]"))
        
        # Give user options for quiz generation
        quiz_source = Prompt.ask(
            "[bright_yellow]How would you like to generate the quiz?[/bright_yellow]",
            choices=["topics", "syllabus", "text"],
            default="topics"
        )
        
        if quiz_source == "topics":
            await self._quiz_from_topics()
        elif quiz_source == "syllabus":
            await self._quiz_from_syllabus()
        else:  # text
            await self._quiz_from_text()
    
    async def _quiz_from_topics(self):
        """Generate quiz from existing database topics"""
        topics = self.db.get_all_topics()
        if not topics:
            self.console.print("[yellow]No topics found. Please analyze a syllabus first or use syllabus/text option.[/yellow]")
            return
        
        shown = topics[:20]
        topics_table = Table(title="Available Topics", border_style="bright_green")
        topics_table.add_column("ID", style="bright_cyan", width=5)
        topics_table.add_column("Topic", style="bright_white")
        
        for i, topic in enumerate(shown, 1):
            topics_table.add_row(str(i), topic.get('name', 'Unknown'))
        
        self.console.print(topics_table)
        
        choice = self._ask_int("[bright_yellow]Select topic number[/bright_yellow]", 1)
        if 1 <= choice <= len(shown):
            selected_topic = shown[choice - 1]
            num_questions = self._ask_int("[bright_yellow]Number of questions[/bright_yellow]", 5)
            
            with self.console.status("[bright_cyan]Generating quiz..."):
                quiz_data = await self.quiz_generator.generate_quiz(selected_topic['name'], num_questions)
            
            if quiz_data:
                await self._take_quiz(quiz_data)
            else:
                self.console.print("[yellow]Could not generate quiz for this topic[/yellow]")
        else:
            self.console.print("[red]Invalid selection[/red]")
    
    async def _quiz_from_syllabus(self):
        """Generate quiz from syllabus file"""
        file_path = Prompt.ask("[bright_cyan]Enter syllabus file path[/bright_cyan]")
        if not file_path or not os.path.exists(file_path):
            self.console.print("[bright_red]File not found. Please check the path.[/bright_red]")
            return
        
        try:
            with self.console.status("[bright_cyan]Loading syllabus..."):
                content = self.syllabus_parser.load_from_file(file_path)
                title = os.path.basename(file_path)
            
            self.console.print(f"[bright_green]Loaded:[/bright_green] {title}")
            
            topic_name = Prompt.ask("[bright_cyan]Quiz topic/subject[/bright_cyan]", default=title)
            num_questions = self._ask_int("[bright_yellow]Number of questions[/bright_yellow]", 5)
            
            # Generate quiz from content
            with self.console.status("[bright_cyan]Generating quiz from syllabus..."):
                quiz_data = await self.quiz_generator.generate_quiz_from_content(content, topic_name, num_questions)
            
            if quiz_data:
                await self._take_quiz(quiz_data)
            else:
                self.console.print("[yellow]Could not generate quiz from this syllabus[/yellow]")
                
        except Exception as e:
            self.console.print(f"[bright_red]Error: {e}[/bright_red]")
    
    async def _quiz_from_text(self):
        """Generate quiz from direct text input"""
        self.console.print("[bright_cyan]Enter your study content (press Enter twice when done):[/bright_cyan]")
        
        lines = []
        empty_lines = 0
        
        while empty_lines < 2:
            try:
                line = input()
                if line.strip() == "":
                    empty_lines += 1
                else:
                    empty_lines = 0
                lines.append(line)
            except (KeyboardInterrupt, EOFError):
                self.console.print("\n[yellow]Input cancelled[/yellow]")
                return
        
        content = "\n".join(lines).strip()
        
        if not content:
            self.console.print("[bright_red]No content provided[/bright_red]")
            return
        
        try:
            topic_name = Prompt.ask("[bright_cyan]Quiz topic/subject[/bright_cyan]", default="Study Material")
            num_questions = self._ask_int("[bright_yellow]Number of questions[/bright_yellow]", 5)
            
            # Generate quiz from content
            with self.console.status("[bright_cyan]Generating quiz from your content..."):
                quiz_data = await self.quiz_generator.generate_quiz_from_content(content, topic_name, num_questions)
            
            if quiz_data:
                await self._take_quiz(quiz_data)
            else:
                self.console.print("[yellow]Could not generate quiz from this content[/yellow]")
                
        except Exception as e:
            self.console.print(f"[bright_red]Error: {e}[/bright_red]")
    
    async def _take_quiz(self, quiz_data, print_only=False):
        """Take an interactive quiz, or print it with the answers (print_only)"""
        questions = quiz_data.get('questions', [])
        if not questions:
            self.console.print(f"[yellow]{quiz_data.get('error') or 'No questions available.'}[/yellow]")
            return

        if print_only:
            from src.quiz_format import quiz_to_markdown
            print(quiz_to_markdown(quiz_data), end="")
            return

        self.console.print(f"\n[bold bright_green]{quiz_data.get('title', 'Quiz')}[/bold bright_green]")
        
        score = 0
        total = len(questions)
        answered = 0
        
        for i, question in enumerate(questions, 1):
            try:
                is_correct = self._ask_quiz_question(i, total, question)
            except (EOFError, KeyboardInterrupt):
                # input ran out (piped input, Ctrl+D) or the user quit
                self.console.print("\n[yellow]Quiz stopped.[/yellow]")
                break
            answered += 1
            if is_correct:
                score += 1

        if not answered:
            self.console.print("[dim]Tip: use --print to get the questions and answers without answering them here.[/dim]")
            return
        percentage = (score / answered) * 100
        self.activity_log.add("quiz", title=quiz_data.get('title', 'Quiz'), score=score,
                              answered=answered, percentage=round(percentage, 1))
        self.console.print(f"\n[bold bright_green]Quiz Complete![/bold bright_green]")
        note = f" ({answered} of {total} answered)" if answered < total else ""
        self.console.print(f"Score: {score}/{answered} ({percentage:.1f}%){note}")

    def _ask_quiz_question(self, i, total, question) -> bool:
        """Show one question, read the answer and say whether it was right."""
        self.console.print(f"\n[bold bright_cyan]Question {i}/{total}:[/bold bright_cyan]")
        self.console.print(question.get('question', ''))
        
        question_type = question.get('type', 'multiple_choice')
        is_correct = False
        
        if question_type == 'multiple_choice':
            options = question.get('options', [])
            if options:
                for j, option in enumerate(options, 1):
                    self.console.print(f"  {j}. {option}")
                
                try:
                    answer = int(Prompt.ask("[bright_yellow]Your answer[/bright_yellow]"))
                    correct_index = question.get('correct_answer', 0)  # 0-based index
                    correct_display = correct_index + 1  # Convert to 1-based for display
                    
                    if answer == correct_display:
                        self.console.print("[bright_green]Correct![/bright_green]")
                        is_correct = True
                    else:
                        correct_option = options[correct_index] if 0 <= correct_index < len(options) else "Unknown"
                        self.console.print(f"[bright_red]Incorrect. The correct answer was {correct_display}: {correct_option}[/bright_red]")
                        
                except ValueError:
                    self.console.print("[red]Invalid answer[/red]")
                    
        elif question_type == 'true_false':
            answer = Prompt.ask("[bright_yellow]True or False (T/F)[/bright_yellow]").upper().strip()
            correct_answer = question.get('correct_answer', True)
            
            if (answer == 'T' and correct_answer) or (answer == 'F' and not correct_answer):
                self.console.print("[bright_green]Correct![/bright_green]")
                is_correct = True
            else:
                correct_text = "True" if correct_answer else "False"
                self.console.print(f"[bright_red]Incorrect. The correct answer was {correct_text}[/bright_red]")
                
        elif question_type == 'short_answer':
            answer = Prompt.ask("[bright_yellow]Your answer[/bright_yellow]").strip()
            correct_answer = question.get('correct_answer', '')
            
            # Simple keyword matching for short answers
            if self._check_short_answer_match(answer, correct_answer):
                self.console.print("[bright_green]Correct![/bright_green]")
                is_correct = True
            else:
                self.console.print(f"[bright_red]Incorrect. Expected: {correct_answer}[/bright_red]")
        
        explanation = question.get('explanation', '')
        if explanation:
            self.console.print(f"[dim]{explanation}[/dim]")
        
        return is_correct
    
    def _check_short_answer_match(self, user_answer: str, correct_answer: str) -> bool:
        """Check if short answer matches expected answer"""
        user_words = set(user_answer.lower().split())
        correct_words = set(correct_answer.lower().split())
        
        # Check for exact match first
        if user_answer.lower().strip() == correct_answer.lower().strip():
            return True
        
        # Check for keyword overlap (60% threshold)
        if correct_words:
            overlap = len(user_words.intersection(correct_words))
            return overlap >= len(correct_words) * 0.6
        
        return False
    
    async def _interactive_progress(self):
        """Interactive progress dashboard"""
        self.console.print(Rule("[bold bright_blue]Progress Dashboard[/bold bright_blue]"))
        
        try:
            progress_data = self.progress_dashboard.get_progress_summary()
            
            progress_table = Table(title="Learning Progress", border_style="bright_green")
            progress_table.add_column("Metric", style="bright_cyan")
            progress_table.add_column("Value", style="bright_white")
            
            week = progress_data['this_week']
            hours, minutes = divmod(progress_data['study_minutes'], 60)
            progress_table.add_row("Topics studied", str(progress_data['topics_studied']))
            progress_table.add_row("Quizzes taken", str(progress_data['quizzes_taken']))
            if progress_data['quizzes_taken']:
                progress_table.add_row("Average quiz score", f"{progress_data['average_score']:.0f}%")
            progress_table.add_row("Study sessions", f"{progress_data['study_sessions']} ({hours}h {minutes}m)")
            progress_table.add_row("Streak", f"{progress_data['current_streak']} day(s), longest {progress_data['longest_streak']}")
            progress_table.add_row("Last 7 days", f"{week['reviews']} reviews, {week['quizzes']} quizzes, {week['minutes']} min studied")
            progress_table.add_row("Reviews due now", str(progress_data['reviews_due']))

            self.console.print(progress_table)
            
            recent_activity = progress_data.get('recent_activity', [])
            if recent_activity:
                activity_table = Table(title="Recent Activity", border_style="bright_blue")
                activity_table.add_column("Date", style="bright_cyan")
                activity_table.add_column("Activity", style="bright_white")
                
                for activity in recent_activity[:5]:
                    activity_table.add_row(
                        activity.get('date', 'Unknown'),
                        activity.get('description', 'No description')
                    )
                
                self.console.print(activity_table)
            
        except Exception as e:
            self.console.print(f"[red]Error loading progress: {e}[/red]")
    
    async def _interactive_goals(self):
        """Interactive goals management"""
        self.console.print(Rule("[bold bright_blue]Study Goals[/bold bright_blue]"))
        
        action = Prompt.ask(
            "[bright_yellow]What would you like to do?[/bright_yellow]",
            choices=["view", "add", "delete"],
            default="view"
        )
        
        if action == "view":
            goals = self.goals_manager.get_all_goals()
            if goals:
                goals_table = Table(title="Your Study Goals", border_style="bright_green")
                goals_table.add_column("Goal", style="bright_cyan")
                goals_table.add_column("Deadline", style="bright_white")
                goals_table.add_column("Progress", style="bright_yellow")
                goals_table.add_column("Status", style="bright_green")
                
                for goal in goals:
                    status = "✓ Complete" if goal.completed else "In Progress"
                    goals_table.add_row(
                        goal.title,
                        goal.deadline[:10],
                        f"{goal.current_value}/{goal.target_value} {goal.unit}",
                        status
                    )
                
                self.console.print(goals_table)
            else:
                self.console.print("[yellow]No goals set yet[/yellow]")
        
        elif action == "add":
            title = Prompt.ask("[bright_cyan]Goal title[/bright_cyan]")
            description = Prompt.ask("[bright_cyan]Goal description[/bright_cyan]")
            goal_type = Prompt.ask("[bright_cyan]Goal type[/bright_cyan]", choices=["daily", "weekly", "monthly", "milestone"], default="weekly")
            target_value = self._ask_int("[bright_cyan]Target value[/bright_cyan]", 1)
            unit = Prompt.ask("[bright_cyan]Unit (minutes, hours, topics, quizzes, sessions, reviews, days)[/bright_cyan]", default="topics")
            days_to_complete = self._ask_int("[bright_cyan]Days to complete[/bright_cyan]", 30)
            
            goal_id = self.goals_manager.create_goal(title, description, goal_type, target_value, unit, days_to_complete)
            self.console.print(f"[bright_green]Goal created with ID: {goal_id}[/bright_green]")

        elif action == "delete":
            goals = self.goals_manager.get_all_goals()
            if not goals:
                self.console.print("[yellow]No goals set yet[/yellow]")
                return
            for i, goal in enumerate(goals, 1):
                self.console.print(f"  {i}. {goal.title}")
            choice = Prompt.ask("[bright_cyan]Goal to delete[/bright_cyan]", choices=[str(i) for i in range(1, len(goals) + 1)])
            goal = goals[int(choice) - 1]
            self.goals_manager.delete_goal(goal.id)
            self.console.print(f"[bright_green]Deleted '{goal.title}'.[/bright_green]")
    

    async def _interactive_bookmarks(self):
        """Interactive bookmark management"""
        self.console.print(Rule("[bold bright_blue]Bookmarks[/bold bright_blue]"))
        
        action = Prompt.ask(
            "[bright_yellow]What would you like to do?[/bright_yellow]",
            choices=["view", "add", "delete"],
            default="view"
        )
        
        if action == "view":
            bookmarks = self.bookmark_manager.get_all_bookmarks()
            if bookmarks:
                bookmarks_table = Table(title="Your Bookmarks", border_style="bright_green")
                bookmarks_table.add_column("Title", style="bright_cyan")
                bookmarks_table.add_column("URL", style="bright_white")
                bookmarks_table.add_column("Notes", style="bright_yellow")
                
                for bookmark in bookmarks[:10]:
                    notes = bookmark.note if hasattr(bookmark, 'note') else 'No notes'
                    if len(notes) > 30:
                        notes = notes[:30] + "..."
                    
                    bookmarks_table.add_row(
                        bookmark.video_title if hasattr(bookmark, 'video_title') else 'Unknown',
                        f"video_id:{bookmark.video_id}"[:40] if hasattr(bookmark, 'video_id') else 'No URL',
                        notes
                    )
                
                self.console.print(bookmarks_table)
            else:
                self.console.print("[yellow]No bookmarks saved yet[/yellow]")
        
        elif action == "add":
            title = Prompt.ask("[bright_cyan]Bookmark title[/bright_cyan]")
            url = Prompt.ask("[bright_cyan]URL[/bright_cyan]")
            notes = Prompt.ask("[bright_cyan]Notes (optional)[/bright_cyan]", default="")
            topic = Prompt.ask("[bright_cyan]Topic[/bright_cyan]", default="General")
            
            # For bookmark manager, we need video_id, video_title, timestamp, note, topic
            bookmark_id = self.bookmark_manager.add_bookmark(
                video_id=url,  # Using URL as video_id for general bookmarks
                video_title=title,
                timestamp="0:00",  # Default timestamp
                note=notes,
                topic=topic
            )
            self.console.print(f"[bright_green]Bookmark saved with ID: {bookmark_id}[/bright_green]")

        elif action == "delete":
            bookmarks = self.bookmark_manager.get_all_bookmarks()
            if not bookmarks:
                self.console.print("[yellow]No bookmarks saved yet[/yellow]")
                return
            for i, bookmark in enumerate(bookmarks, 1):
                self.console.print(f"  {i}. {bookmark.video_title} ({bookmark.topic})")
            choice = Prompt.ask("[bright_cyan]Bookmark to delete[/bright_cyan]", choices=[str(i) for i in range(1, len(bookmarks) + 1)])
            bookmark = bookmarks[int(choice) - 1]
            self.bookmark_manager.delete_bookmark(bookmark.id)
            self.console.print(f"[bright_green]Deleted '{bookmark.video_title}'.[/bright_green]")
    
    def _ask_int(self, label: str, default: int, minimum: int = 1) -> int:
        """Ask for a whole number, asking again instead of crashing on a typo."""
        while True:
            raw = Prompt.ask(label, default=str(default)).strip()
            if raw.isdigit() and int(raw) >= minimum:
                return int(raw)
            self.console.print(f"[red]Enter a whole number of at least {minimum}.[/red]")

    async def _interactive_session(self):
        """Interactive study session with Pomodoro timer"""
        self.console.print(Rule("[bold bright_blue]Study Sessions[/bold bright_blue]"))
        
        if self.study_session_manager.current_session:
            current = self.study_session_manager.current_session
            self.console.print(f"[yellow]A session on '{current.topic}' is already running. End it first with: python main.py session end[/yellow]")
            return

        topic = Prompt.ask("[bright_cyan]Study topic[/bright_cyan]")
        duration = self._ask_int("[bright_yellow]Session duration (minutes)[/bright_yellow]", 25)
        
        session = self.study_session_manager.start_study_session(topic, duration)
        
        self.console.print(f"[bright_green]Starting {duration}-minute study session for: {topic}[/bright_green]")
        self.console.print("[dim]Press Ctrl+C to end session early[/dim]")
        
        try:
            import time
            start_time = time.time()
            end_time = start_time + (duration * 60)
            
            while time.time() < end_time:
                remaining = int(end_time - time.time())
                mins, secs = divmod(remaining, 60)
                
                self.console.print(f"\r[bright_yellow]Time remaining: {mins:02d}:{secs:02d}[/bright_yellow]", end="")
                time.sleep(1)
            
            self.console.print(f"\n[bright_green]Session complete![/bright_green]")
            self.study_session_manager.end_session("completed")
            
        except KeyboardInterrupt:
            self.console.print(f"\n[yellow]Session ended early[/yellow]")
            self.study_session_manager.end_session("interrupted")
    
    async def _interactive_review(self):
        """Interactive spaced repetition review (menu)"""
        self.console.print(Rule("[bold bright_blue]Spaced Repetition Review[/bold bright_blue]"))
        self._review_session()

    def _review_session(self):
        """Ask about each due topic and record the answer.

        The menu used to ask how difficult each topic was (1-3) and count
        "medium" as remembered; now it's a plain yes or no, and it can be
        skipped or stopped part way.
        """
        items = self.spaced_repetition.get_due_topics()
        if not items:
            self.console.print("[bright_green]No topics are due for review right now[/bright_green]")
            return

        self.console.print(f"[bright_green]{len(items)} topic{'s' if len(items) != 1 else ''} due. "
                           "Answer y (remembered), n (didn't), s (skip) or q (stop).[/bright_green]")
        results = []
        for i, item in enumerate(items, 1):
            self.console.print(f"\n[bold bright_cyan]{i}/{len(items)}  {item.topic_name}[/bold bright_cyan]")
            if item.description:
                self.console.print(f"[dim]{item.description}[/dim]")
            try:
                answer = Prompt.ask("Did you remember it?", choices=["y", "n", "s", "q"], default="y")
            except (EOFError, KeyboardInterrupt):
                answer = "q"
            if answer == "q":
                break
            if answer == "s":
                continue
            remembered = answer == "y"
            self.spaced_repetition.mark_review(item.topic_name, remembered)
            stats = self.spaced_repetition.get_topic_stats(item.topic_name)
            days = stats['current_interval']
            results.append(remembered)
            self.console.print(f"[dim]Next review in {days} day{'s' if days != 1 else ''}[/dim]")

        if results:
            self.console.print(f"\n[bright_green]Reviewed {len(results)}: {sum(results)} remembered, "
                               f"{len(results) - sum(results)} to go over again.[/bright_green]")

    async def _handle_analyze_command(self, args):
        """Handle analyze command from CLI.

        With --file or --text it runs without prompts, so it can be scripted.
        Without either it falls back to the interactive flow.
        """
        if not (getattr(args, 'file', None) or getattr(args, 'text', None)):
            await self._interactive_analyze()
            return

        if args.file:
            if not os.path.isfile(args.file):
                self.console.print(f"[red]File not found: {args.file}[/red]")
                return
            try:
                content = self.syllabus_parser.load_from_file(args.file)
            except Exception as e:
                self.console.print(f"[red]Couldn't read {args.file}: {e}[/red]")
                return
            title = os.path.basename(args.file)
        else:
            content = args.text
            title = (content.strip().splitlines() or ["Syllabus"])[0][:60]

        with self.console.status("[bright_cyan]Extracting topics..."):
            topics = await self.syllabus_parser.extract_topics(content, self.ai_client)
        if not topics:
            self.console.print("[yellow]No topics found in that syllabus.[/yellow]")
            return

        syllabus_id = self.db.save_syllabus(title, content)
        topic_ids = self.db.save_topics(syllabus_id, topics)

        table = Table(title=f"{len(topics)} topics from {title}", border_style="bright_green")
        # The topic used to be no_wrap, which squeezed the other columns to
        # nothing in an 80-column terminal.
        table.add_column("#", justify="right", style="dim", min_width=2, no_wrap=True)
        table.add_column("Topic", style="bright_cyan", ratio=2)

        def covers(topic):
            subtopics = topic.get('subtopics') or []
            # A unit kept whole is named after its own list; don't repeat it.
            if all(sub.lower() in topic['name'].lower() for sub in subtopics):
                return ""
            return "; ".join(subtopics)

        show_subtopics = any(covers(t) for t in topics)
        if show_subtopics:
            table.add_column("Covers", ratio=3)
        if args.print_results:
            table.add_column("Description")
        for i, topic in enumerate(topics, 1):
            row = [str(i), topic['name']]
            if show_subtopics:
                row.append(covers(topic))
            if args.print_results:
                row.append(topic.get('description', ''))
            table.add_row(*row)
        self.console.print(table)
        self.console.print(f"[dim]Saved as syllabus #{syllabus_id}.[/dim]")

        topics_videos = {topic['name']: [] for topic in topics}
        if args.search_videos:
            for topic, topic_id in zip(topics, topic_ids):
                with self.console.status(f"[bright_cyan]Finding videos for {topic['name']}..."):
                    videos = await self.youtube_client.search_videos(topic['name'], args.max_videos)
                topics_videos[topic['name']] = videos
                for rank, video in enumerate(videos):
                    if self.db.save_video(video):
                        self.db.link_topic_video(topic_id, video['id'], float(args.max_videos - rank))
            found = sum(len(v) for v in topics_videos.values())
            self.console.print(f"[bright_green]Found {found} videos across {len(topics)} topics.[/bright_green]")
            if self.youtube_client.failed_lookups:
                self.console.print(f"[yellow]{self.youtube_client.failed_lookups} lookups for view counts and durations failed "
                                   "(YouTube is probably rate limiting); those videos show without them.[/yellow]")

        if args.add_to_review:
            added = sum(1 for t in topics if self.spaced_repetition.add_topic(t['name'], t.get('description', '')))
            self.console.print(f"[bright_green]Added {added} topics to your review schedule.[/bright_green]")

        if args.save:
            from src.export_system import ExportSystem
            extension = {"markdown": "md"}.get(args.export_format, args.export_format)
            safe_title = "".join(c if c.isalnum() else "_" for c in title)[:40]
            filename = f"{safe_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extension}"
            path = ExportSystem().export_all_topics(topics_videos, args.export_format, filename)
            self.console.print(f"[bright_green]Saved to {path}[/bright_green]")

    async def _handle_search_command(self, args):
        """Handle search command from CLI"""
        self.console.print(f"[bright_cyan]Searching for videos on: {args.topic}[/bright_cyan]")
        try:
            videos = await self.youtube_client.search_videos(args.topic, args.max_videos)
        except Exception as e:
            self.console.print(f"[red]Search error: {e}[/red]")
            videos = []

        if videos:
            table = Table(title=f"Videos for '{args.topic}'", border_style="bright_green")
            table.add_column("Title", style="bright_cyan", max_width=50)
            table.add_column("Channel", style="bright_white", max_width=24)
            table.add_column("Link", style="bright_blue")
            for video in videos:
                table.add_row(video.get('title', 'Unknown'), video.get('channel', 'Unknown'),
                              f"https://youtu.be/{video.get('id', '')}")
            self.console.print(table)
        else:
            self.console.print("[yellow]No videos found for this topic[/yellow]")

        if getattr(args, 'podcasts', False) or getattr(args, 'papers', False):
            from src.podcast_integrator import PodcastIntegrator
            finder = PodcastIntegrator()
            if args.podcasts:
                episodes = await asyncio.to_thread(finder.search_podcasts, args.topic, 5)
                self._print_link_table(f"Podcast episodes for '{args.topic}'", episodes,
                                       lambda e: e['podcast_name'], "Podcast")
            if args.papers:
                papers = await asyncio.to_thread(finder.search_papers, args.topic, 5)
                self._print_link_table(f"arXiv papers for '{args.topic}'", papers,
                                       lambda p: p['authors'], "Authors")

        if not videos:
            return

        if args.save:
            from src.export_system import ExportSystem
            extension = {"markdown": "md"}.get(args.export_format, args.export_format)
            safe_topic = "".join(c if c.isalnum() else "_" for c in args.topic)[:40]
            path = ExportSystem().export_to_file(videos, args.topic, args.export_format, f"search_{safe_topic}.{extension}")
            self.console.print(f"[bright_green]Results saved to {path}[/bright_green]")

    def _print_link_table(self, title, items, detail, detail_label):
        if not items:
            self.console.print(f"[yellow]{title}: nothing found[/yellow]")
            return
        table = Table(title=title, border_style="bright_green")
        table.add_column("Title", style="bright_cyan", max_width=50)
        table.add_column(detail_label, style="bright_white", max_width=24)
        table.add_column("Link", style="bright_blue")
        for item in items:
            table.add_row(item['title'], detail(item), item['url'])
        self.console.print(table)

    async def _handle_review_command(self, args):
        """Handle review command from CLI"""
        if not args.review_action:
            self.console.print("[red]Error: Review action is required[/red]")
            return
        
        if args.review_action == 'add':
            if getattr(args, 'syllabus_id', None) is not None:
                syllabus = self.db.get_syllabus_by_id(args.syllabus_id)
                if not syllabus:
                    self.console.print(f"[red]No syllabus with ID {args.syllabus_id}. Run 'python main.py history' to see IDs.[/red]")
                    return
                topics = sorted(self.db.get_topics_by_syllabus_id(args.syllabus_id), key=lambda t: t["id"])
                added = [t["name"] for t in topics
                         if self.spaced_repetition.add_topic(t["name"], args.description or f"From {syllabus['title']}")]
                skipped = len(topics) - len(added)
                self.console.print(f"[bright_green]Added {len(added)} topics from '{syllabus['title']}' to the review schedule[/bright_green]"
                                   + (f" [dim]({skipped} already there)[/dim]" if skipped else ""))
                return
            if not args.topic:
                self.console.print("[red]Give a --topic, or --syllabus-id to add a whole syllabus[/red]")
                return
            
            success = self.spaced_repetition.add_topic(args.topic, args.description or "")
            if success:
                self.console.print(f"[bright_green]Added '{args.topic}' to review schedule[/bright_green]")
            else:
                self.console.print(f"[yellow]Topic '{args.topic}' is already in your review schedule[/yellow]")
        
        elif args.review_action == 'list':
            topics = self.spaced_repetition.get_all_topics()
            if args.format != 'table':
                self._print_rows(args.format, topics, ['topic_name', 'mastery_level', 'success_rate',
                                                       'total_reviews', 'next_review_date', 'days_until_review'])
                return
            if not topics:
                self.console.print("[yellow]No topics in your review schedule[/yellow]")
                return
            
            topics_table = Table(title="Your Review Schedule", border_style="bright_green")
            topics_table.add_column("Topic", style="bright_cyan", width=30)
            topics_table.add_column("Mastery", style="bright_white", width=12)
            topics_table.add_column("Success Rate", style="bright_yellow", width=12)
            topics_table.add_column("Next Review", style="bright_blue", width=12)
            
            for topic in topics:
                mastery_color = {
                    'Learning': 'red', 'Beginner': 'yellow', 'Intermediate': 'blue', 
                    'Advanced': 'green', 'Mastered': 'bright_green'
                }.get(topic['mastery_level'], 'white')
                
                next_review_text = "Due now" if topic['days_until_review'] <= 0 else f"{topic['days_until_review']} days"
                
                topics_table.add_row(
                    topic['topic_name'][:27] + "..." if len(topic['topic_name']) > 30 else topic['topic_name'],
                    f"[{mastery_color}]{topic['mastery_level']}[/{mastery_color}]",
                    f"{topic['success_rate']}%",
                    next_review_text
                )
            
            self.console.print(topics_table)
            
            summary = self.spaced_repetition.get_study_summary()
            self.console.print(f"[bright_green]Summary: {summary['total_topics']} topics, {summary['due_now']} due now, {summary['mastered_topics']} mastered[/bright_green]")
        
        elif args.review_action == 'start':
            self._review_session()

        elif args.review_action == 'due':
            due_topics = self.spaced_repetition.get_due_topics()
            if args.format != 'table':
                self._print_rows(args.format, [{'topic_name': t.topic_name, 'description': t.description,
                                                'next_review': t.next_review} for t in due_topics],
                                 ['topic_name', 'description', 'next_review'])
                return
            if not due_topics:
                self.console.print("[bright_green]No topics are due for review right now[/bright_green]")
                return
            
            self.console.print(f"[bright_yellow]You have {len(due_topics)} topic{'s' if len(due_topics) != 1 else ''} due for review[/bright_yellow]")
            
            due_table = Table(title="Topics Due for Review", border_style="bright_red")
            due_table.add_column("No.", style="dim", width=4)
            due_table.add_column("Topic", style="bright_cyan")
            due_table.add_column("Description", style="bright_white")
            
            for i, item in enumerate(due_topics, 1):
                due_table.add_row(
                    str(i),
                    item.topic_name,
                    item.description or "No description"
                )
            
            self.console.print(due_table)
            self.console.print("[dim]Run 'review start' to go through them now.[/dim]")
        
        elif args.review_action == 'mark':
            if not args.topic:
                self.console.print("[red]Error: Topic is required for marking review[/red]")
                return
            
            topic = self.spaced_repetition.resolve(args.topic) or args.topic
            success = self.spaced_repetition.mark_review(topic, args.success)
            if success:
                result_text = "successful" if args.success else "failed"
                stats = self.spaced_repetition.get_topic_stats(topic)
                self.console.print(f"[bright_green]Marked '{topic}' as {result_text} review. "
                                   f"Next review in {stats['current_interval']} day{'s' if stats['current_interval'] != 1 else ''}.[/bright_green]")
            else:
                self.console.print(f"[yellow]Topic '{args.topic}' not found in review schedule[/yellow]")
        
        elif args.review_action == 'stats':
            if args.topic:
                stats = self.spaced_repetition.get_topic_stats(args.topic)
                if not stats:
                    self.console.print(f"[yellow]Topic '{args.topic}' not found[/yellow]")
                    return
                if args.format != 'table':
                    self._print_rows(args.format, [stats],
                                     ['topic_name', 'mastery_level', 'success_rate', 'total_reviews',
                                      'success_streak', 'next_review_date', 'current_interval'])
                    return
                
                stats_panel = Panel(
                    f"Mastery Level: {stats['mastery_level']}\n"
                    f"Success Rate: {stats['success_rate']}%\n"
                    f"Total Reviews: {stats['total_reviews']}\n"
                    f"Success Streak: {stats['success_streak']}\n"
                    f"Next Review: {stats['next_review_date']}\n"
                    f"Current Interval: {stats['current_interval']} days"
                    + self._recent_reviews_line(stats['topic_name']),
                    title=f"Stats for {stats['topic_name']}",
                    border_style="bright_blue"
                )
                self.console.print(stats_panel)
            else:
                summary = self.spaced_repetition.get_study_summary()
                analytics = self.spaced_repetition.get_learning_analytics()
                if args.format != 'table':
                    row = {
                        'total_topics': summary['total_topics'],
                        'due_now': summary['due_now'],
                        'due_today': summary['due_today'],
                        'mastered_topics': summary['mastered_topics'],
                        'average_success_rate': summary['average_success_rate'],
                        'total_reviews': analytics.get('total_reviews', 0),
                        'retention_rate': analytics['retention_rate'],
                    }
                    self._print_rows(args.format, [row], list(row.keys()))
                    return
                
                stats_table = Table(title="Review Statistics", border_style="bright_blue")
                stats_table.add_column("Metric", style="bright_cyan")
                stats_table.add_column("Value", style="bright_white")
                
                stats_table.add_row("Total Topics", str(summary['total_topics']))
                stats_table.add_row("Due Now", str(summary['due_now']))
                stats_table.add_row("Due Today", str(summary['due_today']))
                stats_table.add_row("Mastered Topics", str(summary['mastered_topics']))
                stats_table.add_row("Average Success Rate", f"{summary['average_success_rate']}%")
                stats_table.add_row("Total Reviews", str(analytics.get('total_reviews', 0)))
                stats_table.add_row("Retention Rate", f"{analytics['retention_rate']}%")
                
                self.console.print(stats_table)
        
        elif args.review_action == 'calendar':
            if not self.spaced_repetition.items:
                self.console.print("[yellow]No topics in the review schedule yet[/yellow]")
                return
            directory = os.path.dirname(args.out)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(args.out, 'w', encoding='utf-8', newline='') as f:
                f.write(self.spaced_repetition.to_ics())
            count = len(self.spaced_repetition.items)
            self.console.print(f"[bright_green]Wrote {count} review date{'s' if count != 1 else ''} to {args.out}[/bright_green]")

        elif args.review_action == 'remove':
            if not args.topic:
                self.console.print("[red]Error: Topic is required for removal[/red]")
                return
            
            topic = self.spaced_repetition.resolve(args.topic) or args.topic
            success = self.spaced_repetition.remove_topic(topic)
            if success:
                self.console.print(f"[bright_green]Removed '{topic}' from review schedule[/bright_green]")
            else:
                self.console.print(f"[yellow]Topic '{args.topic}' not found in review schedule[/yellow]")

        elif args.review_action == 'help':
            self.console.print(
                "Spaced repetition commands:\n"
                "  review add --topic NAME [--description TEXT]\n"
                "  review add --syllabus-id ID\n"
                "  review list [--format table|json|csv]\n"
                "  review due [--format table|json|csv]\n"
                "  review start\n"
                "  review mark --topic NAME --success|--failure\n"
                "  review stats [--topic NAME] [--format table|json|csv]\n"
                "  review calendar [--out exports/reviews.ics]\n"
                "  review remove --topic NAME"
            )
    
    @staticmethod
    def _print_rows(fmt, rows, columns):
        """JSON or CSV on stdout, for scripts. --format used to be accepted
        and then ignored."""
        rows = [{c: row.get(c) for c in columns} for row in rows]
        if fmt == 'json':
            print(json.dumps(rows, indent=2))
        else:
            writer = csv.DictWriter(sys.stdout, fieldnames=columns, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)

    def _recent_reviews_line(self, topic):
        recent = self.spaced_repetition.get_review_history(topic, days=365)[:8]
        if not recent:
            return ""
        marks = " ".join("pass" if r['success'] else "fail" for r in recent)
        return f"\nLast reviews (newest first): {marks}"

    async def _handle_goals_command(self, args):
        """Handle goals command from CLI"""
        if not args.action:
            self.console.print("[red]Error: Goals action is required[/red]")
            return
        
        if args.action == 'create':
            if not all([args.title, args.type, args.unit]) or args.target is None:
                self.console.print("[red]Error: Title, type, target, and unit are required for creating goals[/red]")
                return
            if args.target < 1:
                self.console.print("[red]Target must be at least 1.[/red]")
                return
            
            goal_id = self.goals_manager.create_goal(
                title=args.title,
                description=args.description or "",
                goal_type=args.type,
                target_value=args.target,
                unit=args.unit
            )
            self.console.print(f"[bright_green]Goal created with ID: {goal_id}[/bright_green]")
        
        elif args.action == 'list':
            goals = self.goals_manager.get_all_goals()
            if not goals:
                self.console.print("[yellow]No goals set yet[/yellow]")
                return
            
            goals_table = Table(title="Your Study Goals", border_style="bright_green")
            goals_table.add_column("Goal", style="bright_cyan", width=25)
            goals_table.add_column("Type", style="bright_white", width=10)
            goals_table.add_column("Progress", style="bright_yellow", width=15)
            goals_table.add_column("Status", style="bright_blue", width=12)
            goals_table.add_column("Deadline", style="bright_magenta", width=12)
            
            for goal in goals:
                progress_percent = (goal.current_value / goal.target_value * 100) if goal.target_value > 0 else 0
                status = "✓ Complete" if goal.completed else "In Progress"
                status_color = "bright_green" if goal.completed else "bright_yellow"
                
                from datetime import datetime
                try:
                    deadline = datetime.fromisoformat(goal.deadline).strftime('%Y-%m-%d')
                except:
                    deadline = "No deadline"
                
                goals_table.add_row(
                    goal.title[:22] + "..." if len(goal.title) > 25 else goal.title,
                    goal.goal_type.capitalize(),
                    f"{goal.current_value}/{goal.target_value} {goal.unit} ({progress_percent:.1f}%)",
                    f"[{status_color}]{status}[/{status_color}]",
                    deadline
                )
            
            self.console.print(goals_table)
            
            summary = self.goals_manager.get_goal_summary()
            self.console.print(f"[bright_green]Summary: {summary['total_goals']} total, {summary['active_goals']} active, {summary['completed_goals']} completed[/bright_green]")
        
        elif args.action == 'suggest':
            suggestions = self.goals_manager.suggest_goals("beginner")  # Default to beginner
            
            suggestions_table = Table(title="Goal Suggestions", border_style="bright_blue")
            suggestions_table.add_column("Title", style="bright_cyan")
            suggestions_table.add_column("Type", style="bright_white")
            suggestions_table.add_column("Target", style="bright_yellow")
            
            for suggestion in suggestions:
                suggestions_table.add_row(
                    suggestion['title'],
                    suggestion['type'].capitalize(),
                    f"{suggestion['target']} {suggestion['unit']}"
                )
            
            self.console.print(suggestions_table)
            self.console.print("[dim]Use 'goals create' command to add any of these goals[/dim]")
    
    async def _handle_quiz_command(self, args):
        """Handle quiz command from CLI"""
        num_questions = getattr(args, 'num_questions', 5)
        if num_questions < 1:
            self.console.print("[red]Number of questions must be at least 1.[/red]")
            return
        # If specific arguments provided, use them directly
        if hasattr(args, 'topic') and args.topic:
            # Generate quiz for specific topic
            notes = self.topic_notes.text(args.topic)

            if notes:
                # Your own notes beat a quiz on the bare topic name, and work offline.
                with self.console.status("[bright_cyan]Generating quiz from your notes..."):
                    quiz_data = await self.quiz_generator.generate_quiz_from_content(notes, args.topic, num_questions)
            else:
                with self.console.status("[bright_cyan]Generating quiz..."):
                    quiz_data = await self.quiz_generator.generate_quiz(args.topic, num_questions)
            
            if quiz_data:
                await self._take_quiz(quiz_data, print_only=getattr(args, 'print', False))
            else:
                self.console.print("[yellow]Could not generate quiz for this topic[/yellow]")
        
        elif hasattr(args, 'content_file') and args.content_file:
            # Generate quiz from content file
            if not os.path.exists(args.content_file):
                self.console.print(f"[bright_red]File not found: {args.content_file}[/bright_red]")
                return
            
            try:
                with self.console.status("[bright_cyan]Loading content..."):
                    content = self.syllabus_parser.load_from_file(args.content_file)
                    topic_name = os.path.basename(args.content_file)
                
                with self.console.status("[bright_cyan]Generating quiz from file..."):
                    quiz_data = await self.quiz_generator.generate_quiz_from_content(content, topic_name, num_questions)
                
                if quiz_data:
                    await self._take_quiz(quiz_data, print_only=getattr(args, 'print', False))
                else:
                    self.console.print("[yellow]Could not generate quiz from this file[/yellow]")
                    
            except Exception as e:
                self.console.print(f"[bright_red]Error: {e}[/bright_red]")
        
        elif hasattr(args, 'source') and args.source:
            # Use specified source
            if args.source == "topics":
                await self._quiz_from_topics()
            elif args.source == "syllabus":
                await self._quiz_from_syllabus()
            else:  # text
                await self._quiz_from_text()
        
        else:
            # Default to interactive mode
            await self._interactive_quiz()
    
    async def _handle_progress_command(self, args):
        """Handle progress command from CLI"""
        await self._interactive_progress()
    
    async def _handle_session_command(self, args):
        """Handle `session start|break|end|stats`; without an action, open the menu."""
        manager = self.study_session_manager
        action = getattr(args, 'action', None)
        if action == 'start':
            if args.duration < 1:
                self.console.print("[red]Session duration must be at least 1 minute.[/red]")
                return
            current = manager.current_session
            if current:
                self.console.print(f"[yellow]A session on '{current.topic}' is already running. End it first with: python main.py session end[/yellow]")
                return
            session = manager.start_study_session(args.topic, args.duration)
            self.console.print(f"[bright_green]Started a {session.planned_duration}-minute session on '{session.topic}'.[/bright_green]")
        elif action == 'break':
            if manager.take_break(args.break_type):
                minutes = manager.short_break if args.break_type == 'short' else manager.long_break
                self.console.print(f"[bright_green]Take a {minutes}-minute break.[/bright_green]")
            else:
                self.console.print("[yellow]No session is running.[/yellow]")
        elif action == 'end':
            summary = manager.end_session(notes=args.notes or "")
            if "error" in summary:
                self.console.print("[yellow]No session is running.[/yellow]")
                return
            self.console.print(
                f"[bright_green]Session on '{summary['topic']}' ended after {summary['duration']} min "
                f"({summary['breaks_taken']} breaks, focus {summary['focus_score']:.0%}).[/bright_green]")
        elif action == 'stats':
            current = manager.get_session_stats().get("current_session")
            if current:
                self.console.print(
                    f"Running: '{current['topic']}', {current['elapsed_minutes']} of {current['planned_duration']} min, "
                    f"{current['breaks_taken']} breaks")
            past = manager.activity.entries("session")
            if not past:
                if not current:
                    self.console.print("[yellow]No sessions yet. Start one with: python main.py session start --topic TOPIC[/yellow]")
                return
            week_ago = datetime.now() - timedelta(days=7)
            week = [e for e in past if datetime.fromisoformat(e["date"]) >= week_ago]

            def minutes(entries):
                total = 0
                for e in entries:
                    try:
                        total += int(e.get("minutes") or 0)
                    except (ValueError, TypeError):
                        pass
                return total

            p_word = "session" if len(past) == 1 else "sessions"
            w_word = "session" if len(week) == 1 else "sessions"
            self.console.print(f"{len(past)} {p_word}, {minutes(past)} min in all; "
                               f"{len(week)} {w_word}, {minutes(week)} min in the last 7 days.")
            by_topic = {}
            for e in past:
                key = e.get("topic") or "?"
                try:
                    mins = int(e.get("minutes") or 0)
                except (ValueError, TypeError):
                    mins = 0
                by_topic[key] = by_topic.get(key, 0) + mins
            table = Table(title="Time per topic", header_style="bold bright_cyan")
            table.add_column("Topic")
            table.add_column("Minutes", justify="right")
            for topic, total in sorted(by_topic.items(), key=lambda kv: -kv[1])[:10]:
                table.add_row(topic, str(total))
            self.console.print(table)
        else:
            await self._interactive_session()
    
    async def _handle_bookmarks_command(self, args):
        """Handle `bookmarks add|list|search|export`; without an action, open the menu."""
        manager = self.bookmark_manager
        action = getattr(args, 'action', None)
        if action == 'add':
            bookmark_id = manager.add_bookmark(args.video_id, args.video_title, args.timestamp, args.note,
                                               args.topic, args.tags or [], args.importance or 3)
            self.console.print(f"[bright_green]Bookmark saved ({bookmark_id}).[/bright_green]")
        elif action in ('list', 'search'):
            if action == 'search':
                bookmarks = manager.search_bookmarks(args.query)
            elif args.topic:
                bookmarks = manager.get_bookmarks_by_topic(args.topic)
            else:
                bookmarks = manager.get_all_bookmarks()
            if not bookmarks:
                self.console.print("[yellow]No bookmarks found.[/yellow]")
                return
            table = Table(title=f"{len(bookmarks)} bookmark(s)", header_style="bold bright_cyan")
            table.add_column("Video")
            table.add_column("At")
            table.add_column("Note")
            table.add_column("Topic")
            table.add_column("Link", style="dim")
            for b in bookmarks:
                table.add_row(b.video_title, b.timestamp, b.note, b.topic,
                              f"https://youtu.be/{b.video_id}?t={b.timestamp_seconds}")
            self.console.print(table)
        elif action == 'export':
            path = manager.export_bookmarks(args.format)
            self.console.print(f"[bright_green]Exported to {path}[/bright_green]")
        else:
            await self._interactive_bookmarks()
    
    async def _handle_platforms_command(self, args):
        """Course links for a topic from Coursera, Khan Academy and edX."""
        with self.console.status(f"Searching course sites for '{args.topic}'..."):
            results = await self.platform_integrator.search_all_platforms(args.topic, args.max_results)
        self.console.print(f"[bold]Courses for {args.topic}[/bold]")
        for courses in results.values():
            for c in courses:
                provider = f" [dim]({c['provider']})[/dim]" if c.get('type') != 'search' and c.get('provider') else ""
                self.console.print(f"\n[bright_cyan]{c['platform']}[/bright_cyan]  {c['title']}{provider}")
                self.console.print(c.get('url', ''), soft_wrap=True, highlight=False)
    
    async def _handle_config_command(self, args):
        """Handle config command from CLI"""
        if not hasattr(args, 'config_action') or not args.config_action:
            # No subcommand, show interactive config menu
            self.config_manager.show_config_menu()
            return
        
        if args.config_action == 'show':
            self.config_manager.show_current_config()
        
        elif args.config_action == 'youtube':
            if hasattr(args, 'key') and args.key:
                if self.config_manager.update_env_key('YOUTUBE_API_KEY', args.key):
                    self.console.print("[bright_green]✅ YouTube API key updated successfully![/bright_green]")
                else:
                    self.console.print("[red]❌ Failed to update YouTube API key[/red]")
            else:
                # Interactive YouTube API configuration
                self.config_manager.configure_youtube_api()
        
        elif args.config_action == 'gemini':
            if hasattr(args, 'key') and args.key:
                if self.config_manager.update_env_key('GEMINI_API_KEY', args.key):
                    self.console.print("[bright_green]✅ Gemini API key updated successfully![/bright_green]")
                else:
                    self.console.print("[red]❌ Failed to update Gemini API key[/red]")
            else:
                # Interactive Gemini API configuration
                self.config_manager.configure_gemini_api()
        
        elif args.config_action == 'test':
            service = getattr(args, 'service', 'all')
            if service == 'all':
                self.config_manager.test_api_connections()
            else:
                config = self.config_manager.load_config()
                if service == 'youtube':
                    youtube_key = config.get('YOUTUBE_API_KEY', '')
                    if youtube_key and youtube_key != 'your_youtube_api_key_here':
                        self.config_manager._test_youtube_api(youtube_key)
                    else:
                        self.console.print("[yellow]YouTube API key not configured[/yellow]")
                elif service == 'gemini':
                    gemini_key = config.get('GEMINI_API_KEY', '')
                    if gemini_key and gemini_key != 'your_gemini_api_key_here_optional':
                        self.config_manager._test_gemini_api(gemini_key)
                    else:
                        self.console.print("[yellow]Gemini API key not configured[/yellow]")
        
        elif args.config_action == 'reset':
            self.config_manager.reset_configuration()
        
        else:
            self.console.print(f"[yellow]Unknown config action: {args.config_action}[/yellow]")
    
    def _show_help(self):
        """Show help information"""
        help_text = """
[bold bright_cyan]Syllabo[/bold bright_cyan]

[bright_white]Available Commands:[/bright_white]
• analyze    - Analyze syllabus and extract topics
• search     - Search for educational videos
• review     - Spaced repetition system
• goals      - Study goals management
• quiz       - Interactive quizzes from topics, syllabus, or text
• progress   - Learning progress dashboard
• session    - Study sessions with Pomodoro timer
• bookmarks  - Smart bookmarks management
• platforms  - Course links from Coursera, Khan Academy and edX
• notes      - Your notes per topic (quiz --topic uses them)
• plan       - Spread topics over the days before an exam
• export     - Save topics and resources as CSV, HTML or Markdown

[bright_white]Examples:[/bright_white]
  python main.py analyze --file syllabus.pdf
  python main.py search --topic "Machine Learning"
  python main.py review add --topic "Neural Networks"
  python main.py notes add --topic "Paging" --text "..."
  python main.py plan --exam 2026-05-31 --out plan.ics
  python main.py goals create --title "Daily Study" --type daily --target 30 --unit minutes

[bright_white]Interactive Mode:[/bright_white]
  python main.py interactive

For detailed help on any command, use:
  python main.py [command] --help
        """
        
        help_panel = Panel(
            help_text,
            title="[bold bright_blue]Help & Documentation[/bold bright_blue]",
            border_style="bright_blue",
            padding=(1, 2)
        )
        
        self.console.print(help_panel)
    
    def _display_topic_video_summary(self, analysis: Dict, topic_name: str):
        """Display concise video analysis summary"""
        primary = analysis.get('primary_resource')
        if primary:
            content_type = "Video" if primary.get('type') != 'playlist' else "Playlist"
            self.console.print(f"[bright_green]✓ Best {content_type}:[/bright_green] {primary['title']}")
            self.console.print(f"  Channel: {primary['channel']} | Score: {primary.get('composite_score', 0):.1f}/10")
            
            coverage = analysis.get('topic_coverage_details', {})
            if coverage:
                completeness = coverage.get('learning_completeness', 0)
                self.console.print(f"  Coverage: {completeness:.0f}% of expected topics")
                
                missing = coverage.get('missing_subtopics', [])
                if missing and len(missing) <= 3:
                    self.console.print(f"  [yellow]Missing: {', '.join(missing)}[/yellow]")
        
        supp_videos = len(analysis.get('supplementary_videos', []))
        supp_playlists = len(analysis.get('supplementary_playlists', []))
        if supp_videos or supp_playlists:
            self.console.print(f"  [dim]+ {supp_videos} supplementary videos, {supp_playlists} playlists[/dim]")
    
    async def _generate_topic_notes(self, content: Dict, topic_name: str):
        """Generate notes for a topic's primary content"""
        try:
            self.notes_generator.set_user_preferences({
                'generate_notes': True,
                'generate_questions': True,
                'notes_style': 'concise'
            })
            
            # Generate notes without status display to avoid conflicts
            notes_data = await self.notes_generator.generate_study_notes(topic_name, content, None)
            
            notes_count = len(notes_data.get('notes', []))
            questions_count = len(notes_data.get('questions', []))
            concepts_count = len(notes_data.get('key_concepts', []))
            
            self.console.print(f"[bright_green]✓ Generated:[/bright_green] {notes_count} notes, {questions_count} questions, {concepts_count} key concepts")
            
            return {
                'notes_count': notes_count,
                'questions_count': questions_count,
                'concepts_count': concepts_count,
                'notes_data': notes_data
            }
                
        except Exception as e:
            self.console.print(f"[red]Error generating notes: {e}[/red]")
            return None
    
    async def _find_topic_resources(self, topic_name: str, preferences: Dict):
        """Find learning resources for a specific topic"""
        self.console.print(f"[bright_cyan]Finding resources for: {topic_name}[/bright_cyan]")
        
        try:
            resource_pref = preferences.get('resource_preference', 'both')
            topic_resources = await self.resource_finder._find_topic_resources(topic_name, resource_pref)
            
            books_count = len(topic_resources.get('books', []))
            courses_count = len(topic_resources.get('courses', []))
            other_count = len(topic_resources.get('resources', []))
            
            if books_count or courses_count or other_count:
                self.console.print(f"[bright_green]✓ Found:[/bright_green] {books_count} books, {courses_count} courses, {other_count} other resources")
                
                all_resources = topic_resources.get('books', []) + topic_resources.get('courses', []) + topic_resources.get('resources', [])
                
                if all_resources:
                    top_resource = all_resources[0]
                    self.console.print(f"  [bright_white]Top recommendation:[/bright_white] {top_resource.get('title', 'Unknown')}")
                
                # Prepare detailed results for summary
                topic_resources['all_resources'] = all_resources
                return topic_resources
            else:
                self.console.print(f"[yellow]No resources found for {topic_name}[/yellow]")
                return None
                
        except Exception as e:
            self.console.print(f"[red]Error finding resources for {topic_name}: {e}[/red]")
            return None
    
    async def _interactive_notes(self):
        """Interactive notes generation"""
        self.console.print(Rule("[bold bright_blue]Generate Study Notes[/bold bright_blue]"))
        
        preferences = self.notes_generator.ask_user_preferences()
        
        if not preferences.get('generate_notes') and not preferences.get('generate_questions'):
            self.console.print("[yellow]No content generation selected[/yellow]")
            return
        
        topic = Prompt.ask("[bright_cyan]Enter topic for note generation[/bright_cyan]")
        if not topic:
            self.console.print("[red]No topic provided[/red]")
            return
        
        content_source = Prompt.ask(
            "[bright_yellow]Content source[/bright_yellow]",
            choices=["video_search", "manual_input"],
            default="video_search"
        )
        
        if content_source == "video_search":
            # Search for a video and generate notes
            with self.console.status(f"[bright_cyan]Searching for {topic} content..."):
                try:
                    videos = await self.youtube_client.search_videos(topic, 3)
                    if videos:
                        # Use the first video
                        video = videos[0]
                        self.console.print(f"[bright_green]Using video: {video['title']}[/bright_green]")
                        
                        notes_data = await self.notes_generator.generate_study_notes(topic, video, None)
                        self._display_generated_notes(notes_data, preferences)
                    else:
                        self.console.print("[yellow]No videos found for the topic[/yellow]")
                except Exception as e:
                    self.console.print(f"[red]Error: {e}[/red]")
        
        else:
            # Manual content input
            content_text = Prompt.ask("[bright_cyan]Enter content text or description[/bright_cyan]")
            if content_text:
                mock_video = {
                    'title': f"Manual content for {topic}",
                    'description': content_text,
                    'id': 'manual_input',
                    'channel': 'User Input'
                }
                
                notes_data = await self.notes_generator.generate_study_notes(topic, mock_video, content_text)
                self._display_generated_notes(notes_data, preferences)
    
    def _display_generated_notes(self, notes_data: Dict, preferences: Dict):
        """Display generated notes and questions"""
        self.console.print(f"\n[bold bright_green]Generated Study Materials for '{notes_data['topic']}'[/bold bright_green]")
        
        if notes_data.get('notes') and preferences.get('generate_notes'):
            self.console.print(f"\n[bold bright_cyan]Study Notes:[/bold bright_cyan]")
            for i, note in enumerate(notes_data['notes'], 1):
                self.console.print(f"{i}. {note}")
        
        if notes_data.get('questions') and preferences.get('generate_questions'):
            self.console.print(f"\n[bold bright_yellow]Study Questions:[/bold bright_yellow]")
            for i, question in enumerate(notes_data['questions'], 1):
                self.console.print(f"{i}. {question}")
        
        if notes_data.get('key_concepts'):
            self.console.print(f"\n[bold bright_magenta]Key Concepts:[/bold bright_magenta]")
            for concept in notes_data['key_concepts']:
                self.console.print(f"• {concept}")
        
        if notes_data.get('study_tips'):
            self.console.print(f"\n[bold bright_blue]Study Tips:[/bold bright_blue]")
            for tip in notes_data['study_tips']:
                self.console.print(f"• {tip}")
    
    def _interactive_config(self):
        """Interactive configuration management"""
        self.config_manager.show_config_menu()
    
    async def _comprehensive_analysis_workflow(self, topics: List[Dict], syllabus_title: str):
        """Comprehensive analysis workflow with resource saving"""
        if not topics:
            return
        
        self.console.print(Rule("[bold bright_green]Resource Discovery[/bold bright_green]"))
        
        # Ask user if they want to find resources with direct links
        find_resources = Prompt.ask(
            "[bright_yellow]Find learning resources with direct links?[/bright_yellow]",
            choices=["yes", "no"],
            default="yes"
        )
        
        if find_resources == "yes":
            # Extract topic names for resource finding
            topic_names = [topic.get('name', '') for topic in topics if topic.get('name')]
            
            with self.console.status("[bright_cyan]Finding resources with direct links..."):
                # Find resources for all topics
                all_resources = await self.resource_finder.find_resources_for_syllabus(topic_names, 'both')
                
                # Use video search for coverage
                youtube_resources = await self._search_videos_for_syllabus(syllabus_title, topic_names)
                
                # Combine resources
                combined_resources = self._combine_all_resources(all_resources, youtube_resources)
            
            if combined_resources:
                self.console.print(f"[bright_green]Found resources for {syllabus_title}![/bright_green]")
                
                self._display_resource_summary(combined_resources)
                
                # Show detailed video breakdown if search was used
                if 'study_order' in combined_resources:
                    self._display_enhanced_video_results(combined_resources)
                
                # Ask if user wants to save resources
                save_resources = Prompt.ask(
                    "[bright_yellow]Save these resources with direct links for future reference?[/bright_yellow]",
                    choices=["yes", "no"],
                    default="yes"
                )
                
                if save_resources == "yes":
                    saved_files = self.resource_manager.save_learning_resources(
                        syllabus_title, combined_resources, include_links=True
                    )
                    
                    self.console.print("[bright_green]Resources saved in multiple formats:[/bright_green]")
                    for format_type, file_path in saved_files.items():
                        self.console.print(f"  📄 {format_type.upper()}: {file_path}")
                    
                    self.console.print("\n[bright_cyan]You can now:[/bright_cyan]")
                    self.console.print("  • Click links in the HTML file to go directly to resources")
                    self.console.print("  • Reference the text file anytime")
                    self.console.print("  • Import the CSV into spreadsheet apps")
                
                # Ask if user wants to create a quiz from these resources
                create_quiz = Prompt.ask(
                    "[bright_yellow]Create a quiz based on these resources?[/bright_yellow]",
                    choices=["yes", "no"],
                    default="yes"
                )
                
                if create_quiz == "yes":
                    await self._create_resource_based_quiz(syllabus_title, combined_resources)
    
    async def _find_youtube_resources_for_topics(self, topics: List[str]) -> Dict:
        """Find YouTube videos and playlists for topics"""
        youtube_resources = {'videos': [], 'playlists': []}
        
        for topic in topics[:2]:  # Limit to 2 topics for speed
            try:
                # Search for videos
                videos = await self.youtube_client.search_videos(topic, max_results=3)
                youtube_resources['videos'].extend(videos)
                
                # Search for playlists
                playlists = await self.youtube_client.search_playlists(topic, max_results=2)
                youtube_resources['playlists'].extend(playlists)
                
            except Exception as e:
                self.logger.error(f"Error finding YouTube resources for {topic}: {e}")
        
        return youtube_resources
    
    async def _search_videos_for_syllabus(self, syllabus_title: str, topic_names: List[str]) -> Dict:
        """Use video search for syllabus coverage"""
        try:
            # Create syllabus text from topic names
            syllabus_text = f"{syllabus_title}. Topics: {', '.join(topic_names)}"
            
            # Use search
            search_results = await self.topic_video_search.search_topics(
                syllabus_text, max_videos_per_topic=4
            )
            
            # Convert to expected format
            youtube_resources = {
                'videos': search_results.get('comprehensive_videos', []),
                'playlists': [],  # Search focuses on videos
                'topic_coverage': search_results.get('topic_coverage', {}),
                'missing_topics': search_results.get('missing_topics', []),
                'study_order': search_results.get('recommended_study_order', []),
                'channel_diversity': search_results.get('channel_diversity', {})
            }
            
            self.logger.info(f"Search found {len(youtube_resources['videos'])} videos with {youtube_resources['channel_diversity'].get('total_channels', 0)} different channels")
            
            return youtube_resources
            
        except Exception as e:
            self.logger.error(f"Video search failed: {e}")
            # Fallback to original method
            return await self._find_youtube_resources_for_topics(topic_names[:3])
    
    def _combine_all_resources(self, general_resources: Dict, youtube_resources: Dict) -> Dict:
        """Combine general resources with YouTube resources"""
        combined = general_resources.copy()
        combined['videos'] = list(combined.get('videos', [])) + list(youtube_resources.get('videos', []))
        combined['playlists'] = list(combined.get('playlists', [])) + list(youtube_resources.get('playlists', []))
        for key in ('topic_coverage', 'missing_topics', 'study_order', 'channel_diversity'):
            if key in youtube_resources:
                combined[key] = youtube_resources[key]
        return combined
    
    def _display_resource_summary(self, resources: Dict):
        """Display a summary of found resources with video information"""
        summary_table = Table(title="Resources Found", border_style="bright_green")
        summary_table.add_column("Type", style="bright_cyan")
        summary_table.add_column("Count", style="bright_white")
        summary_table.add_column("Examples", style="bright_yellow")
        
        # Only process actual resource lists, not metadata
        resource_types_to_display = ['videos', 'playlists', 'books', 'courses', 'free_resources', 'paid_resources']
        
        for resource_type, items in resources.items():
            if resource_type in resource_types_to_display and isinstance(items, list) and items:
                count = len(items)
                examples = []
                for item in items[:2]:
                    if isinstance(item, dict):
                        title = item.get('title', 'Unknown')
                    elif isinstance(item, str):
                        title = item
                    else:
                        title = str(item)
                    examples.append(title[:30] + "..." if len(title) > 30 else title)
                examples_str = ", ".join(examples)
                summary_table.add_row(resource_type.title(), str(count), examples_str)
        
        self.console.print(summary_table)
        
        if 'channel_diversity' in resources:
            diversity = resources['channel_diversity']
            self.console.print(f"\n[bright_cyan]Video Diversity:[/bright_cyan]")
            self.console.print(f"   Channels: {diversity.get('total_channels', 0)}")
            self.console.print(f"   Diversity Score: {diversity.get('diversity_score', 0):.2f}")
        
        if 'missing_topics' in resources and resources['missing_topics']:
            self.console.print(f"\n[bright_yellow]⚠️  Topics needing more coverage:[/bright_yellow]")
            for topic in resources['missing_topics'][:3]:
                self.console.print(f"   • {topic}")
        
        if 'topic_coverage' in resources:
            coverage = resources['topic_coverage']
            excellent_topics = [t for t, info in coverage.items() if info.get('coverage_quality') == 'Excellent']
            if excellent_topics:
                self.console.print(f"\n[bright_green]✅ Well-covered topics:[/bright_green]")
                for topic in excellent_topics[:3]:
                    self.console.print(f"   • {topic}")
    
    def _display_enhanced_video_results(self, resources: Dict):
        """Display video search results with study order and topic coverage"""
        if 'study_order' not in resources:
            return
        
        study_order = resources['study_order']
        if not study_order:
            return
        
        self.console.print(f"\n[bold bright_blue]Recommended Study Order[/bold bright_blue]")
        
        study_table = Table(border_style="bright_blue")
        study_table.add_column("Order", style="bright_cyan", width=5)
        study_table.add_column("Video Title", style="bright_white", width=40)
        study_table.add_column("Channel", style="bright_green", width=20)
        study_table.add_column("Duration", style="bright_yellow", width=8)
        study_table.add_column("Views", style="bright_magenta", width=10)
        
        for i, video in enumerate(study_order[:8], 1):  # Show top 8 in study order
            title = video.get('title', 'Unknown')[:37] + "..." if len(video.get('title', '')) > 40 else video.get('title', 'Unknown')
            channel = video.get('channel', 'Unknown')[:17] + "..." if len(video.get('channel', '')) > 20 else video.get('channel', 'Unknown')
            duration = video.get('duration', 'Unknown')
            views = f"{video.get('view_count', 0):,}"
            
            study_table.add_row(str(i), title, channel, duration, views)
        
        self.console.print(study_table)
        
        if 'topic_coverage' in resources:
            self._display_topic_coverage_breakdown(resources['topic_coverage'])
    
    def _display_topic_coverage_breakdown(self, topic_coverage: Dict):
        """Display detailed topic coverage information"""
        if not topic_coverage:
            return
        
        self.console.print(f"\n[bold bright_green]Topic Coverage Analysis[/bold bright_green]")
        
        coverage_table = Table(border_style="bright_green")
        coverage_table.add_column("Topic", style="bright_cyan", width=25)
        coverage_table.add_column("Videos", style="bright_white", width=8)
        coverage_table.add_column("Quality", style="bright_yellow", width=12)
        coverage_table.add_column("Best Video", style="bright_green", width=35)
        
        for topic, info in list(topic_coverage.items())[:6]:  # Show top 6 topics
            video_count = info.get('video_count', 0)
            quality = info.get('coverage_quality', 'Unknown')
            
            best_video = "No videos found"
            if info.get('videos'):
                best_video = info['videos'][0].get('title', 'Unknown')[:32] + "..." if len(info['videos'][0].get('title', '')) > 35 else info['videos'][0].get('title', 'Unknown')
            
            # Color code quality
            quality_color = {
                'Excellent': '[bright_green]Excellent[/bright_green]',
                'Good': '[bright_yellow]Good[/bright_yellow]',
                'Fair': '[bright_blue]Fair[/bright_blue]',
                'Limited': '[bright_red]Limited[/bright_red]',
                'No coverage': '[red]None[/red]'
            }.get(quality, quality)
            
            coverage_table.add_row(
                topic[:22] + "..." if len(topic) > 25 else topic,
                str(video_count),
                quality_color,
                best_video
            )
        
        self.console.print(coverage_table)
    
    async def _create_resource_based_quiz(self, topic: str, resources: Dict):
        """Create a quiz based on the found resources"""
        try:
            num_questions = self._ask_int("[bright_yellow]How many questions for the quiz?[/bright_yellow]", 10)
            
            difficulty = Prompt.ask(
                "[bright_yellow]Quiz difficulty?[/bright_yellow]",
                choices=["easy", "medium", "hard", "mixed"],
                default="mixed"
            )
            
            with self.console.status("[bright_cyan]Creating quiz from your resources..."):
                quiz_data = await self.persistent_quiz_manager.create_quiz_from_resources(
                    topic, resources, num_questions, difficulty
                )
            
            if quiz_data:
                self.console.print(f"[bright_green]Created quiz: {quiz_data.get('title')}[/bright_green]")
                self.console.print(f"Questions: {quiz_data.get('total_questions', 0)}")
                self.console.print(f"Estimated time: {quiz_data.get('estimated_time', 0)} minutes")
                
                # Ask if user wants to take the quiz now
                take_now = Prompt.ask(
                    "[bright_yellow]Take the quiz now?[/bright_yellow]",
                    choices=["yes", "no"],
                    default="yes"
                )
                
                if take_now == "yes":
                    await self._take_persistent_quiz(quiz_data)
                else:
                    self.console.print("[bright_cyan]Quiz saved! You can take it later from 'Saved Quizzes' menu.[/bright_cyan]")
            
        except Exception as e:
            self.console.print(f"[red]Error creating quiz: {e}[/red]")
    
    async def _interactive_resource_finder(self):
        """Interactive resource finder with direct links"""
        self.console.print(Rule("[bold bright_blue]Resource Finder[/bold bright_blue]"))
        
        topic = Prompt.ask("[bright_cyan]What topic would you like to find resources for?[/bright_cyan]")
        
        if not topic:
            self.console.print("[red]Please enter a topic[/red]")
            return
        
        try:
            with self.console.status("[bright_cyan]Finding resources with direct links..."):
                # Find general resources
                general_resources = await self.resource_finder.find_resources_for_syllabus([topic], 'both')
                
                # Find YouTube resources
                youtube_resources = await self._find_youtube_resources_for_topics([topic])
                
                # Combine resources
                combined_resources = self._combine_all_resources(general_resources, youtube_resources)
            
            if combined_resources:
                self.console.print(f"[bright_green]Found resources for '{topic}'![/bright_green]")
                
                self._display_resource_summary(combined_resources)
                
                self._show_sample_direct_links(combined_resources)
                
                # Ask to save
                save_resources = Prompt.ask(
                    "[bright_yellow]Save these resources with direct links?[/bright_yellow]",
                    choices=["yes", "no"],
                    default="yes"
                )
                
                if save_resources == "yes":
                    saved_files = self.resource_manager.save_learning_resources(
                        topic, combined_resources, include_links=True
                    )
                    
                    self.console.print("[bright_green]Resources saved![/bright_green]")
                    for format_type, file_path in saved_files.items():
                        self.console.print(f"  📄 {format_type.upper()}: {file_path}")
                
                # Ask to create quiz
                create_quiz = Prompt.ask(
                    "[bright_yellow]Create a quiz from these resources?[/bright_yellow]",
                    choices=["yes", "no"],
                    default="no"
                )
                
                if create_quiz == "yes":
                    await self._create_resource_based_quiz(topic, combined_resources)
            else:
                self.console.print("[yellow]No resources found for this topic[/yellow]")
                
        except Exception as e:
            self.console.print(f"[red]Error finding resources: {e}[/red]")
    
    def _show_sample_direct_links(self, resources: Dict):
        """Show sample direct links to demonstrate the feature"""
        self.console.print("\n[bright_cyan]📎 Sample Direct Links:[/bright_cyan]")
        
        if 'videos' in resources and resources['videos']:
            video = resources['videos'][0]
            if isinstance(video, dict) and 'direct_link' in video:
                title = video.get('title', 'Video')[:40]
                self.console.print(f"🎥 {title}...")
                self.console.print(f"   🔗 {video['direct_link']}")
        
        if 'playlists' in resources and resources['playlists']:
            playlist = resources['playlists'][0]
            if isinstance(playlist, dict) and 'direct_link' in playlist:
                title = playlist.get('title', 'Playlist')[:40]
                self.console.print(f"{title}...")
                self.console.print(f"   🔗 {playlist['direct_link']}")
        
        self.console.print("[dim]All links will be saved in the files for easy access![/dim]\n")
    
    async def _interactive_saved_resources(self):
        """Interactive management of saved resources"""
        self.console.print(Rule("[bold bright_blue]Saved Resources[/bold bright_blue]"))
        
        saved_resources = self.resource_manager.get_saved_resources()
        
        if not saved_resources:
            self.console.print("[yellow]No saved resources found[/yellow]")
            return
        
        resources_table = Table(title="Your Saved Resources", border_style="bright_green")
        resources_table.add_column("ID", style="bright_cyan", width=3)
        resources_table.add_column("Topic", style="bright_white")
        resources_table.add_column("Generated", style="bright_yellow")
        resources_table.add_column("Resources", style="bright_green")
        
        for i, resource in enumerate(saved_resources, 1):
            generated_date = resource.get('generated_at', '')[:10]  # Just date part
            resources_table.add_row(
                str(i),
                resource.get('topic', 'Unknown'),
                generated_date,
                str(resource.get('total_count', 0))
            )
        
        self.console.print(resources_table)
        
        # Ask what to do
        action = Prompt.ask(
            "[bright_yellow]What would you like to do?[/bright_yellow]",
            choices=["view", "create_quiz", "back"],
            default="view"
        )
        
        if action == "view":
            choice = self._ask_int("[bright_yellow]Select resource ID to view[/bright_yellow]", 1)
            if 1 <= choice <= len(saved_resources):
                selected = saved_resources[choice - 1]
                resource_data = self.resource_manager.load_saved_resources(selected['file'])
                
                if resource_data:
                    self.console.print(f"\n[bright_green]Resources for: {resource_data.get('topic')}[/bright_green]")
                    self._display_resource_summary(resource_data.get('resources', {}))
                    
                    self.console.print(f"\n[bright_cyan]Saved files:[/bright_cyan]")
                    base_name = selected['file'].replace('.json', '')
                    self.console.print(f"📄 Text: {base_name.replace('data/resources/', 'exports/')}.txt")
                    self.console.print(f"CSV: {base_name.replace('data/resources/', 'exports/')}.csv")
                    self.console.print(f"🌐 HTML: {base_name.replace('data/resources/', 'exports/')}.html")
            else:
                self.console.print("[red]Invalid selection[/red]")
        
        elif action == "create_quiz":
            choice = self._ask_int("[bright_yellow]Select resource ID to create quiz from[/bright_yellow]", 1)
            if 1 <= choice <= len(saved_resources):
                selected = saved_resources[choice - 1]
                resource_data = self.resource_manager.load_saved_resources(selected['file'])
                
                if resource_data:
                    await self._create_resource_based_quiz(
                        resource_data.get('topic', 'Unknown'),
                        resource_data.get('resources', {})
                    )
            else:
                self.console.print("[red]Invalid selection[/red]")
    
    async def _interactive_saved_quizzes(self):
        """Interactive management of saved quizzes"""
        self.console.print(Rule("[bold bright_blue]Saved Quizzes[/bold bright_blue]"))
        
        saved_quizzes = self.persistent_quiz_manager.get_saved_quizzes()
        
        if not saved_quizzes:
            self.console.print("[yellow]No saved quizzes found[/yellow]")
            self.console.print("[bright_cyan]Create quizzes from the main menu or when analyzing syllabi![/bright_cyan]")
            return
        
        quizzes_table = Table(title="Your Saved Quizzes", border_style="bright_green")
        quizzes_table.add_column("ID", style="bright_cyan", width=3)
        quizzes_table.add_column("Title", style="bright_white")
        quizzes_table.add_column("Questions", style="bright_yellow", width=10)
        quizzes_table.add_column("Attempts", style="bright_green", width=10)
        quizzes_table.add_column("Best Score", style="bright_magenta", width=12)
        quizzes_table.add_column("Source", style="bright_blue", width=10)
        
        for i, quiz in enumerate(saved_quizzes, 1):
            quizzes_table.add_row(
                str(i),
                quiz.get('title', 'Unknown')[:30] + ("..." if len(quiz.get('title', '')) > 30 else ""),
                str(quiz.get('total_questions', 0)),
                str(quiz.get('attempts', 0)),
                f"{quiz.get('best_score', 0):.1f}%",
                quiz.get('source_type', 'unknown')
            )
        
        self.console.print(quizzes_table)
        
        # Ask what to do
        action = Prompt.ask(
            "[bright_yellow]What would you like to do?[/bright_yellow]",
            choices=["take", "stats", "delete", "back"],
            default="take"
        )
        
        if action == "take":
            await self._select_and_take_quiz(saved_quizzes)
        elif action == "stats":
            await self._show_quiz_statistics(saved_quizzes)
        elif action == "delete":
            await self._delete_quiz(saved_quizzes)
    
    async def _select_and_take_quiz(self, saved_quizzes: List[Dict]):
        """Select and take a saved quiz"""
        choice = self._ask_int("[bright_yellow]Select quiz ID to take[/bright_yellow]", 1)
        if 1 <= choice <= len(saved_quizzes):
            selected_quiz = saved_quizzes[choice - 1]
            quiz_data = self.persistent_quiz_manager.load_quiz(selected_quiz['id'])
            
            if quiz_data:
                await self._take_persistent_quiz(quiz_data)
            else:
                self.console.print("[red]Error loading quiz[/red]")
        else:
            self.console.print("[red]Invalid selection[/red]")
    
    async def _take_persistent_quiz(self, quiz_data: Dict):
        """Take a persistent quiz and save results"""
        self.console.print(f"\n[bold bright_green]{quiz_data.get('title', 'Quiz')}[/bold bright_green]")
        self.console.print(f"Questions: {quiz_data.get('total_questions', 0)}")
        self.console.print(f"Estimated time: {quiz_data.get('estimated_time', 0)} minutes")
        
        if quiz_data.get('source_resources'):
            self.console.print("[bright_cyan]Based on your saved learning resources[/bright_cyan]")
        
        questions = quiz_data.get('questions', [])
        if not questions:
            self.console.print(f"[yellow]{quiz_data.get('error') or 'No questions available.'}[/yellow]")
            return
        
        score = 0
        total = len(questions)
        answered = 0
        answers = []
        start_time = datetime.now()
        
        for i, question in enumerate(questions, 1):
            self.console.print(f"\n[bold bright_cyan]Question {i}/{total}:[/bold bright_cyan]")
            self.console.print(question.get('question', ''))
            
            question_type = question.get('type', 'multiple_choice')
            user_answer = None
            is_correct = False
            
            try:
                if question_type == 'multiple_choice':
                    options = question.get('options', [])
                    if options:
                        for j, option in enumerate(options, 1):
                            self.console.print(f"  {j}. {option}")
                        
                        try:
                            answer = int(Prompt.ask("[bright_yellow]Your answer[/bright_yellow]"))
                            user_answer = answer
                            correct_index = question.get('correct_answer', 0)
                            
                            if isinstance(correct_index, str):
                                # If correct_answer is the actual text, find its index
                                try:
                                    correct_index = options.index(correct_index)
                                except ValueError:
                                    correct_index = 0
                            
                            correct_display = correct_index + 1
                            
                            if answer == correct_display:
                                self.console.print("[bright_green]✓ Correct![/bright_green]")
                                is_correct = True
                            else:
                                correct_option = options[correct_index] if 0 <= correct_index < len(options) else "Unknown"
                                self.console.print(f"[bright_red]✗ Incorrect. The correct answer was {correct_display}: {correct_option}[/bright_red]")
                                
                        except ValueError:
                            self.console.print("[red]Invalid answer[/red]")
                            user_answer = "invalid"
                            
                elif question_type == 'true_false':
                    answer = Prompt.ask("[bright_yellow]True or False (T/F)[/bright_yellow]").upper().strip()
                    user_answer = answer
                    correct_answer = question.get('correct_answer', True)
                    
                    if (answer == 'T' and correct_answer) or (answer == 'F' and not correct_answer):
                        self.console.print("[bright_green]✓ Correct![/bright_green]")
                        is_correct = True
                    else:
                        correct_text = "True" if correct_answer else "False"
                        self.console.print(f"[bright_red]✗ Incorrect. The correct answer was {correct_text}[/bright_red]")
                        
                elif question_type == 'short_answer':
                    answer = Prompt.ask("[bright_yellow]Your answer[/bright_yellow]").strip()
                    user_answer = answer
                    correct_answer = question.get('correct_answer', '')
                    
                    if self._check_short_answer_match(answer, correct_answer):
                        self.console.print("[bright_green]✓ Correct![/bright_green]")
                        is_correct = True
                    else:
                        self.console.print(f"[bright_red]✗ Incorrect. Expected: {correct_answer}[/bright_red]")
            except (EOFError, KeyboardInterrupt):
                self.console.print("\n[yellow]Quiz stopped.[/yellow]")
                break

            answered += 1
            explanation = question.get('explanation', '')
            if explanation:
                self.console.print(f"[dim]{explanation}[/dim]")
            
            resource_ref = question.get('resource_reference', '')
            if resource_ref:
                self.console.print(f"[dim]Related to: {resource_ref}[/dim]")
            
            if is_correct:
                score += 1
            
            answers.append({
                'question_number': i,
                'question': question.get('question', ''),
                'user_answer': user_answer,
                'correct_answer': question.get('correct_answer'),
                'is_correct': is_correct,
                'explanation': explanation
            })
        
        if not answered:
            return

        end_time = datetime.now()
        time_taken = int((end_time - start_time).total_seconds() / 60)
        
        percentage = (score / answered) * 100
        self.activity_log.add("quiz", title=quiz_data.get('title', 'Quiz'), score=score,
                              answered=answered, percentage=round(percentage, 1))
        self.console.print(f"\n[bold bright_green]Quiz Complete![/bold bright_green]")
        note = f" ({answered} of {total} answered)" if answered < total else ""
        self.console.print(f"Score: {score}/{answered} ({percentage:.1f}%){note}")
        self.console.print(f"Time taken: {time_taken} minutes")
        
        quiz_id = quiz_data.get('id')
        if quiz_id and answered == total:
            success = self.persistent_quiz_manager.save_quiz_attempt(
                quiz_id, score, total, answers, time_taken
            )
            
            if success:
                self.console.print("[bright_green]Results saved![/bright_green]")
                
                # Show improvement if this isn't the first attempt
                stats = self.persistent_quiz_manager.get_quiz_statistics(quiz_id)
                if stats and stats.get('total_attempts', 0) > 1:
                    trend = stats.get('improvement_trend', '')
                    if trend == "Improving":
                        self.console.print("[bright_green]📈 You're improving! Keep it up![/bright_green]")
                    elif trend == "Stable":
                        self.console.print("[bright_yellow]Consistent performance[/bright_yellow]")
            else:
                self.console.print("[yellow]Could not save results[/yellow]")
    
    async def _show_quiz_statistics(self, saved_quizzes: List[Dict]):
        """Show detailed statistics for a quiz"""
        choice = self._ask_int("[bright_yellow]Select quiz ID to view stats[/bright_yellow]", 1)
        if 1 <= choice <= len(saved_quizzes):
            selected_quiz = saved_quizzes[choice - 1]
            stats = self.persistent_quiz_manager.get_quiz_statistics(selected_quiz['id'])
            
            if stats:
                self.console.print(f"\n[bold bright_green]Statistics: {stats.get('quiz_title')}[/bold bright_green]")
                
                stats_table = Table(border_style="bright_blue")
                stats_table.add_column("Metric", style="bright_cyan")
                stats_table.add_column("Value", style="bright_white")
                
                stats_table.add_row("Total Attempts", str(stats.get('total_attempts', 0)))
                stats_table.add_row("Best Score", f"{stats.get('best_score', 0):.1f}%")
                stats_table.add_row("Average Score", f"{stats.get('average_score', 0):.1f}%")
                stats_table.add_row("Latest Score", f"{stats.get('latest_score', 0):.1f}%")
                stats_table.add_row("Trend", stats.get('improvement_trend', 'Unknown'))
                
                self.console.print(stats_table)
                
                recent_attempts = stats.get('attempts_history', [])
                if recent_attempts:
                    self.console.print("\n[bright_cyan]Recent Attempts:[/bright_cyan]")
                    for attempt in recent_attempts[-3:]:
                        date = attempt.get('timestamp', '')[:10]
                        score = attempt.get('percentage', 0)
                        self.console.print(f"  📅 {date}: {score:.1f}%")
            else:
                self.console.print("[red]Could not load statistics[/red]")
        else:
            self.console.print("[red]Invalid selection[/red]")
    
    async def _delete_quiz(self, saved_quizzes: List[Dict]):
        """Delete a saved quiz"""
        choice = self._ask_int("[bright_yellow]Select quiz ID to delete[/bright_yellow]", 1)
        if 1 <= choice <= len(saved_quizzes):
            selected_quiz = saved_quizzes[choice - 1]
            
            # Confirm deletion
            confirm = Prompt.ask(
                f"[bright_red]Delete quiz '{selected_quiz.get('title', 'Unknown')}'? This cannot be undone.[/bright_red]",
                choices=["yes", "no"],
                default="no"
            )
            
            if confirm == "yes":
                success = self.persistent_quiz_manager.delete_quiz(selected_quiz['id'])
                if success:
                    self.console.print("[bright_green]Quiz deleted successfully[/bright_green]")
                else:
                    self.console.print("[red]Error deleting quiz[/red]")
            else:
                self.console.print("[yellow]Deletion cancelled[/yellow]")
        else:
            self.console.print("[red]Invalid selection[/red]")
    
    # Helper methods for AI learning features
    async def _handle_history_command(self, args):
        """List recently analyzed syllabi (`history`)."""
        syllabi = self.db.get_recent_syllabi(max(1, args.limit))
        if not syllabi:
            self.console.print("[yellow]No syllabi analyzed yet. Try: python main.py analyze --file your_syllabus.pdf[/yellow]")
            return
        table = Table(title="Recent syllabi", header_style="bold bright_cyan")
        table.add_column("ID", justify="right", style="dim")
        table.add_column("Title")
        table.add_column("Topics", justify="right")
        table.add_column("Analyzed", style="dim")
        for syllabus in syllabi:
            topics = self.db.get_topics_by_syllabus_id(syllabus["id"])
            table.add_row(str(syllabus["id"]), syllabus["title"] or "(untitled)",
                          str(len(topics)), str(syllabus["created_at"] or ""))
        self.console.print(table)
        self.console.print("[dim]Export one with: python main.py export --syllabus-id ID --format markdown[/dim]")

    async def _handle_export_command(self, args):
        """Export a syllabus's topics and saved videos (`export`)."""
        from src.export_system import ExportSystem

        syllabus = self.db.get_syllabus_by_id(args.syllabus_id)
        if not syllabus:
            self.console.print(f"[red]No syllabus with ID {args.syllabus_id}. Run 'python main.py history' to see IDs.[/red]")
            return
        topics = self.db.get_topics_by_syllabus_id(args.syllabus_id)
        if not topics:
            self.console.print(f"[yellow]'{syllabus['title']}' has no topics to export.[/yellow]")
            return

        topics_videos = {topic["name"]: self.db.get_topic_videos(topic["id"]) for topic in topics}
        video_count = sum(len(v) for v in topics_videos.values())

        if args.preview:
            table = Table(title=f"Preview: {syllabus['title']}", header_style="bold bright_cyan")
            table.add_column("Topic")
            table.add_column("Saved videos", justify="right")
            table.add_column("Top video")
            for name, videos in topics_videos.items():
                table.add_row(name, str(len(videos)), videos[0].get("title", "") if videos else "-")
            self.console.print(table)
            if Prompt.ask("Save this export?", choices=["y", "n"], default="y") != "y":
                return

        extension = {"markdown": "md"}.get(args.format, args.format)
        safe_title = "".join(c if c.isalnum() else "_" for c in syllabus["title"] or "syllabus")[:40]
        filename = f"{safe_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extension}"
        path = ExportSystem().export_all_topics(topics_videos, args.format, filename)
        self.console.print(f"[green]Exported {len(topics_videos)} topics and {video_count} videos to {path}[/green]")

    async def _interactive_my_notes(self):
        """Menu for notes per topic: list, add, read, quiz."""
        from types import SimpleNamespace
        await self._handle_notes_command(SimpleNamespace(action='list'))
        choice = Prompt.ask("[bright_yellow]Add a note, read a topic's notes, or quiz yourself on them?[/bright_yellow]",
                            choices=["add", "read", "quiz", "back"], default="add")
        if choice == "back":
            return
        topic = Prompt.ask("[bright_yellow]Topic[/bright_yellow]").strip()
        if not topic:
            return
        if choice == "add":
            text = Prompt.ask("[bright_yellow]Note (or a file path)[/bright_yellow]").strip()
            is_file = os.path.isfile(text)
            await self._handle_notes_command(SimpleNamespace(action='add', topic=topic,
                                                             text=None if is_file else text, file=text if is_file else None))
        elif choice == "read":
            await self._handle_notes_command(SimpleNamespace(action='show', topic=topic))
        else:
            await self._handle_quiz_command(SimpleNamespace(topic=topic, num_questions=self._ask_int("Number of questions", 5)))

    async def _handle_notes_command(self, args):
        """notes add|show|list|delete|export"""
        notes = self.topic_notes
        action = getattr(args, 'action', None)
        if action == 'add':
            topic = (args.topic or "").strip()
            if not topic:
                self.console.print("[yellow]Give a topic name with --topic.[/yellow]")
                return
            text = args.text or ""
            if args.file:
                if not os.path.exists(args.file):
                    self.console.print(f"[bright_red]File not found: {args.file}[/bright_red]")
                    return
                try:
                    text = self.syllabus_parser.load_from_file(args.file)
                except Exception as e:
                    self.console.print(f"[bright_red]Couldn't read {args.file}: {e}[/bright_red]")
                    return
            elif not text and not sys.stdin.isatty():
                text = sys.stdin.read()  # cat lecture.txt | python main.py notes add --topic ...
            if not text.strip():
                self.console.print("[yellow]Give the note with --text or --file, or pipe it in.[/yellow]")
                return
            count = notes.add(topic, text)
            self.console.print(f"[bright_green]Saved. '{escape(topic)}' has {count} note{'s' if count != 1 else ''}.[/bright_green]")
            if count == 1:
                self.console.print(f"[dim]Quiz yourself on it: python main.py quiz --topic \"{escape(topic)}\"[/dim]")
        elif action == 'show':
            entries = notes.get(args.topic)
            if not entries:
                self.console.print(f"[yellow]No notes for '{escape(args.topic)}'.[/yellow]")
                return
            for i, entry in enumerate(entries, 1):
                self.console.print(Panel(escape(entry['text']), title=f"{i}", subtitle=entry.get('added', '')[:16].replace('T', ' '),
                                         title_align='left', border_style='bright_cyan'))
        elif action == 'list':
            topics = notes.topics()
            if not topics:
                self.console.print('[yellow]No notes yet. Add one: python main.py notes add --topic "Graphs" --text "..."[/yellow]')
                return
            table = Table(title="Notes", border_style="bright_cyan")
            table.add_column("Topic", style="bright_white")
            table.add_column("Notes", justify="right")
            table.add_column("Last added")
            for t in topics:
                table.add_row(escape(t['topic']), str(t['count']), t['last'][:16].replace('T', ' '))
            self.console.print(table)
        elif action == 'delete':
            if notes.delete(args.topic, args.number):
                what = f"note {args.number}" if args.number is not None else "all notes"
                self.console.print(f"[bright_green]Deleted {what} for '{escape(args.topic)}'.[/bright_green]")
            else:
                suffix = f" (number {args.number})" if args.number is not None else ""
                self.console.print(f"[yellow]Nothing to delete for '{escape(args.topic)}'{suffix}.[/yellow]")
        elif action == 'export':
            markdown = notes.to_markdown(args.topic)
            if not markdown:
                self.console.print("[yellow]No notes to export.[/yellow]")
                return
            if args.out:
                directory = os.path.dirname(args.out)
                if directory:
                    os.makedirs(directory, exist_ok=True)
                with open(args.out, 'w', encoding='utf-8') as f:
                    f.write(markdown)
                self.console.print(f"[bright_green]Wrote {args.out}[/bright_green]")
            else:
                print(markdown)
        else:
            self.console.print("Use: notes add | show | list | delete | export (python main.py notes -h)")

    async def _handle_plan_command(self, args):
        """Spread a syllabus's topics over the days before an exam (`plan`)."""
        from src.study_plan import build_plan, plan_to_ics

        try:
            exam = date.fromisoformat(args.exam)
            start = date.fromisoformat(args.start) if args.start else date.today()
        except ValueError:
            self.console.print("[red]Dates have to look like 2026-05-31.[/red]")
            return
        if args.syllabus_id is not None:
            syllabus = self.db.get_syllabus_by_id(args.syllabus_id)
        else:
            recent = self.db.get_recent_syllabi(1)
            syllabus = self.db.get_syllabus_by_id(recent[0]["id"]) if recent else None
        if not syllabus:
            self.console.print("[red]No syllabus found. Analyze one first, or check IDs with 'python main.py history'.[/red]")
            return
        topics = [t["name"] for t in sorted(self.db.get_topics_by_syllabus_id(syllabus["id"]), key=lambda t: t["id"])]
        title = syllabus["title"] or "Exam"
        try:
            plan = build_plan(topics, start, exam, max(0, args.revision_days))
        except ValueError as e:
            self.console.print(f"[red]Can't make a plan: {e}.[/red]")
            return

        table = Table(title=f"Study plan: {escape(title)}", header_style="bold bright_cyan")
        table.add_column("Date", style="dim")
        table.add_column("Day")
        table.add_column("What to do")
        for day, kind, names in plan:
            what = {"study": "; ".join(names), "revision": "[yellow]Revision[/yellow]",
                    "exam": "[bold red]Exam[/bold red]"}[kind]
            table.add_row(day.isoformat(), day.strftime("%a"), what)
        self.console.print(table)
        study_days = sum(1 for _, kind, _ in plan if kind == "study")
        self.console.print(f"[dim]{len(topics)} topics over {study_days} study days.[/dim]")
        if args.out:
            directory = os.path.dirname(args.out)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(args.out, "w", encoding="utf-8", newline="") as f:
                f.write(plan_to_ics(plan, title))
            self.console.print(f"[green]Saved the plan to {args.out}[/green]")

    async def _handle_ai_status_command(self, args):
        """Show which AI services are configured and optionally test them (`ai-status`)."""
        self.console.print(Panel(self.ai_client.get_service_status(), title="AI services", border_style="bright_cyan"))
        if not args.test:
            self.console.print("[dim]Add --test to send a short request to each service.[/dim]")
            return
        with self.console.status("Testing AI services..."):
            results = await self.ai_client.test_services()
        table = Table(header_style="bold bright_cyan")
        table.add_column("Service")
        table.add_column("Status")
        for name, ok in results.items():
            table.add_row(name, "[green]working[/green]" if ok else "[red]not responding[/red]")
        self.console.print(table)

async def main():
    """Main application entry point"""
    
    # Check for first-run setup
    from src.setup_manager import SetupManager
    setup_manager = SetupManager()
    
    if setup_manager.should_run_setup(sys.argv[1:], interactive=sys.stdin.isatty()):
        setup_success = await setup_manager.run_first_time_setup()
        if not setup_success:
            print("Setup was cancelled. You can run Syllabo again to retry setup.")
            return
        
        # Reload environment after setup
        from dotenv import load_dotenv
        load_dotenv(override=True)
    
    # If no arguments provided, go directly to interactive mode
    if len(sys.argv) == 1:
        app = SyllaboMain()
        app.print_banner()
        
        # Interactive menu loop
        while True:
            command = app.show_interactive_menu()
            
            if command == 'exit':
                app.console.print("[dim]Progress is saved in data/.[/dim]")
                break
            try:
                if command == 'help':
                    from src.cli.commands import create_parser
                    parser = create_parser()
                    app.console.print(Rule("[bold bright_yellow]Available Commands[/bold bright_yellow]"))
                    parser.print_help()
                    Prompt.ask("\n[dim]Press Enter to continue[/dim]", default="")
                else:
                    await app._handle_interactive_command(command)
                    Prompt.ask("\n[dim]Press Enter to continue[/dim]", default="")
                    app.console.clear()
                    app.print_banner()
            except EOFError:
                app.console.print("[dim]Progress is saved in data/.[/dim]")
                break
        return
    
    # Handle command line arguments
    from src.cli.commands import create_parser
    parser = create_parser()
    args = parser.parse_args()
    app = SyllaboMain()
    
    try:
        # Handle different commands
        if args.command == 'analyze':
            await app._handle_analyze_command(args)
        elif args.command == 'search':
            await app._handle_search_command(args)
        elif args.command == 'review':
            await app._handle_review_command(args)
        elif args.command == 'goals':
            await app._handle_goals_command(args)
        elif args.command == 'quiz':
            await app._handle_quiz_command(args)
        elif args.command == 'progress':
            await app._handle_progress_command(args)
        elif args.command == 'session':
            await app._handle_session_command(args)
        elif args.command == 'bookmarks':
            await app._handle_bookmarks_command(args)
        elif args.command == 'platforms':
            await app._handle_platforms_command(args)
        elif args.command == 'config':
            await app._handle_config_command(args)
        elif args.command == 'history':
            await app._handle_history_command(args)
        elif args.command == 'export':
            await app._handle_export_command(args)
        elif args.command == 'plan':
            await app._handle_plan_command(args)
        elif args.command == 'notes':
            await app._handle_notes_command(args)
        elif args.command == 'ai-status':
            await app._handle_ai_status_command(args)
        elif args.command == 'interactive':
            # Interactive mode
            while True:
                try:
                    app.print_banner()
                    command = app.show_interactive_menu()
                    
                    if command == 'exit':
                        app.console.print("[bright_green]Thanks for using Syllabo![/bright_green]")
                        break
                    elif command == 'help':
                        app._show_help()
                        Prompt.ask("\n[dim]Press Enter to continue[/dim]", default="")
                    else:
                        await app._handle_interactive_command(command)
                        Prompt.ask("\n[dim]Press Enter to continue[/dim]", default="")
                        app.console.clear()
                except (KeyboardInterrupt, EOFError):
                    app.console.print("\n[bright_green]Thanks for using Syllabo![/bright_green]")
                    break
        else:
            parser.print_help()
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
