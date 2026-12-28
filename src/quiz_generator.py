from typing import Dict, List
import json
from datetime import datetime
from .ai_client import AIClient
from .database import SyllaboDatabase
from .logger import SyllaboLogger

from .cloze import NO_AI_MESSAGE, make_cloze_questions


class QuizGenerator:
    """Generate interactive quizzes from video content and notes"""
    
    def __init__(self, ai_client: AIClient = None, db: SyllaboDatabase = None):
        self.ai_client = ai_client or AIClient()
        self.db = db or SyllaboDatabase()
        self.logger = SyllaboLogger("quiz_generator")
    
    def _quiz(self, topic: str, questions: List[Dict], content: str = "", error: str = "") -> Dict:
        quiz = {
            "title": f"Quiz: {topic}",
            "topic": topic,
            "questions": questions,
            "created_at": datetime.now().isoformat(),
            "difficulty": self._assess_difficulty(content) if content else "intermediate",
        }
        if error:
            quiz["error"] = error
        return quiz

    def _cloze_quiz(self, content: str, topic: str, num_questions: int) -> Dict:
        questions = make_cloze_questions(content, num_questions)
        if questions:
            return self._quiz(topic, questions, content)
        return self._quiz(topic, [], content, "That material is too short to build questions from. "
                                             "Use a longer text, or set a Gemini key.")

    async def generate_quiz_from_content(self, content: str, topic: str,
                                       num_questions: int = 5) -> Dict:
        """Generate quiz questions from study material.

        With a Gemini key the model writes the questions. Without one, or if
        the model's answer can't be used, the questions are fill-in-the-blank
        ones built from the material itself. It used to make up placeholder
        questions with options like "Option A".
        """
        if num_questions <= 0:
            return self._quiz(topic, [], content)
        if not content or len(content.strip()) < 10:
            return self._quiz(topic, [], error="There's no material to build a quiz from.")
        if not getattr(self.ai_client, "use_gemini", False):
            return self._cloze_quiz(content, topic, num_questions)

        try:
            prompt = f"""Create {num_questions} quiz questions based on this specific content: "{content}"

IMPORTANT: Respond ONLY with valid JSON in this exact format:
{{
    "questions": [
        {{
            "question": "What is pandas in Python?",
            "type": "multiple_choice",
            "options": ["A data analysis library", "A web framework", "A game engine", "An image editor"],
            "correct_answer": 0,
            "explanation": "Pandas is a powerful data analysis and manipulation library for Python"
        }}
    ]
}}

Requirements:
- Generate exactly {num_questions} questions SPECIFICALLY about: {content}
- Base questions on the actual content provided, not generic topics
- Use types: multiple_choice, true_false, short_answer
- For multiple_choice: provide 4 options and correct_answer index (0-3)
- For true_false: set correct_answer to true or false
- For short_answer: provide expected answer as string
- Questions must be directly related to "{content}"
- NO extra text, ONLY JSON"""
            
            response = await self.ai_client.get_completion(prompt)
            
            # Try to parse JSON response with improved error handling
            if response and response.strip():
                # Clean up the response - sometimes AI adds extra text
                response = response.strip()
                
                # Multiple strategies to extract JSON
                json_content = self._extract_json_from_response(response)
                
                if json_content:
                    try:
                        quiz_data = json.loads(json_content)
                        questions = quiz_data.get("questions", [])
                        
                        if questions and len(questions) > 0:
                            # Validate and clean questions
                            valid_questions = []
                            for q in questions:
                                if isinstance(q, dict) and self._validate_question(q):
                                    valid_questions.append(q)
                                    if len(valid_questions) >= num_questions:
                                        break
                            
                            if valid_questions:
                                quiz = {
                                    "title": f"Quiz: {topic}",
                                    "topic": topic,
                                    "questions": valid_questions,
                                    "created_at": datetime.now().isoformat(),
                                    "difficulty": self._assess_difficulty(content)
                                }
                                return quiz
                        
                    except json.JSONDecodeError as je:
                        self.logger.error(f"JSON parsing error: {je}")
                        self.logger.debug(f"Problematic JSON content: {json_content[:200]}...")
                
                raise ValueError("Could not parse AI response")

        except Exception as e:
            self.logger.error(f"AI quiz generation failed: {e}")
        return self._cloze_quiz(content, topic, num_questions)
    
    def take_quiz(self, quiz: Dict) -> Dict:
        """Interactive quiz taking session"""
        results = {
            "topic": quiz["topic"],
            "total_questions": len(quiz["questions"]),
            "correct_answers": 0,
            "answers": [],
            "score": 0.0,
            "completed_at": datetime.now().isoformat()
        }
        
        if not quiz["questions"]:
            print("No questions available.")
            return results

        print(f"\nStarting quiz: {quiz['topic']}")
        print(f"Questions: {len(quiz['questions'])}")
        print("-" * 50)
        
        for i, question in enumerate(quiz["questions"], 1):
            print(f"\nQuestion {i}: {question['question']}")
            
            if question["type"] == "multiple_choice":
                for j, option in enumerate(question["options"]):
                    print(f"{chr(65+j)}. {option}")
                
                user_answer = input("Your answer (A/B/C/D): ").upper().strip()
                correct_index = question["correct_answer"]
                correct_letter = chr(65 + correct_index)
                
                is_correct = user_answer == correct_letter
                
            elif question["type"] == "true_false":
                user_answer = input("True or False (T/F): ").upper().strip()
                is_correct = (user_answer == "T" and question["correct_answer"]) or \
                           (user_answer == "F" and not question["correct_answer"])
                
            else:  # short_answer
                user_answer = input("Your answer: ").strip()
                is_correct = self._check_short_answer(user_answer, question["correct_answer"])
            
            if is_correct:
                print("Correct!")
                results["correct_answers"] += 1
            else:
                print(f"Incorrect. {question.get('explanation', '')}")
            
            results["answers"].append({
                "question": question["question"],
                "user_answer": user_answer,
                "correct": is_correct
            })
        
        results["score"] = (results["correct_answers"] / results["total_questions"]) * 100
        
        print(f"\nQuiz completed!")
        print(f"Score: {results['score']:.1f}% ({results['correct_answers']}/{results['total_questions']})")
        
        return results
    
    async def generate_quiz(self, topic_name: str, num_questions: int = 5) -> Dict:
        """Generate a quiz about a topic name. Needs a model; there's no material to quote."""
        if not getattr(self.ai_client, "use_gemini", False):
            return self._quiz(topic_name, [], error=NO_AI_MESSAGE)
        quiz = await self.generate_quiz_from_content(f"the topic {topic_name}", topic_name, num_questions)
        if not quiz.get("questions"):
            quiz["error"] = "Gemini didn't return usable questions. Try again, or use --content-file."
        return quiz
    
    def _assess_difficulty(self, content: str) -> str:
        """Assess content difficulty level"""
        word_count = len(content.split())
        if word_count < 200:
            return "beginner"
        elif word_count < 500:
            return "intermediate"
        else:
            return "advanced"
    
    def _validate_question(self, question: Dict) -> bool:
        """Validate that a question has all required fields"""
        required_fields = ['question', 'type']
        
        for field in required_fields:
            if field not in question or not question[field]:
                return False
        
        question_type = question.get('type', '')
        
        if question_type == 'multiple_choice':
            options = question.get('options', [])
            correct_answer = question.get('correct_answer')
            
            if not isinstance(options, list) or len(options) < 2:
                return False
            if isinstance(correct_answer, bool) or not isinstance(correct_answer, int):
                return False
            if correct_answer < 0 or correct_answer >= len(options):
                return False
                
        elif question_type == 'true_false':
            correct_answer = question.get('correct_answer')
            if correct_answer is None or not isinstance(correct_answer, bool):
                return False
                
        elif question_type == 'short_answer':
            correct_answer = question.get('correct_answer')
            if not correct_answer or not isinstance(correct_answer, str):
                return False
        else:
            return False
        
        return True
    
    def _extract_json_from_response(self, response: str) -> str:
        """Extract JSON content from AI response using multiple strategies"""
        # Strategy 1: Find complete JSON object
        start_idx = response.find('{')
        if start_idx != -1:
            brace_count = 0
            end_idx = start_idx
            
            for i, char in enumerate(response[start_idx:], start_idx):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_idx = i + 1
                        break
            
            if brace_count == 0:
                json_content = response[start_idx:end_idx]
                # Basic validation
                if json_content.count('{') == json_content.count('}'):
                    return json_content
        
        # Strategy 2: Look for JSON between code blocks
        import re
        json_blocks = re.findall(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_blocks:
            return json_blocks[0]
        
        # Strategy 3: Clean up common AI response issues
        cleaned = response.replace('```json', '').replace('```', '').strip()
        if cleaned.startswith('{') and cleaned.endswith('}'):
            return cleaned
        
        return None
    
    def _check_short_answer(self, user_answer: str, correct_answer: str) -> bool:
        """Check if short answer is approximately correct"""
        user_words = set(user_answer.lower().split())
        correct_words = set(correct_answer.lower().split())
        if not correct_words:
            return False
        
        overlap = len(user_words.intersection(correct_words))
        return overlap >= len(correct_words) * 0.6  # 60% word overlap
