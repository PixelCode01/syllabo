from urllib.parse import quote_plus
from typing import Dict, List
import requests
from bs4 import BeautifulSoup
import asyncio
import re
from .logger import SyllaboLogger
class PlatformIntegrator:
    """Course links from Coursera, Khan Academy and edX."""
    
    def __init__(self):
        self.logger = SyllaboLogger("platform_integrator")
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    async def search_coursera(self, topic: str, max_results: int = 5) -> List[Dict]:
        """Coursera courses for a topic, from its search page or a short built-in list."""
        if max_results <= 0:
            return []
        try:
            # Try web scraping first, then fallback to database
            search_url = f"https://www.coursera.org/search?query={quote_plus(topic)}"
            response = self.session.get(search_url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            courses = []
            course_cards = soup.find_all('div', class_='cds-CommonCard-container')[:max_results]
            
            for card in course_cards:
                title_elem = card.find('h3')
                provider_elem = card.find('p', class_='cds-ProductCard-partnerNames')
                rating_elem = card.find('span', class_='cds-CommonCard-ratings')
                
                if title_elem:
                    link = card.find('a', href=True)
                    href = link['href'] if link else ''
                    url = href if href.startswith('http') else (f"https://www.coursera.org{href}" if href else '')
                    course = {
                        'platform': 'Coursera',
                        'title': title_elem.get_text(strip=True),
                        'provider': provider_elem.get_text(strip=True) if provider_elem else 'Unknown',
                        'rating': rating_elem.get_text(strip=True) if rating_elem else 'N/A',
                        'type': 'course',
                        'url': url,
                        'free': 'audit' in card.get_text().lower()
                    }
                    courses.append(course)
            
            if courses:
                return courses
        except Exception as e:
            self.logger.warning(f"Failed to search Coursera: {e}")
        # Coursera's page is mostly built with JavaScript, so this is the usual path.
        return self._get_coursera_courses_from_database(topic, max_results)
    
    def _get_coursera_courses_from_database(self, topic: str, max_results: int) -> List[Dict]:
        """Get Coursera courses from internal database"""
        topic_lower = topic.lower()
        
        # Course database
        coursera_courses = {
            'python': [
                {
                    'platform': 'Coursera',
                    'title': 'Python for Everybody Specialization',
                    'provider': 'University of Michigan',
                    'type': 'specialization',
                    'url': 'https://www.coursera.org/specializations/python',
                    'free': True,
                    'duration': '8 months',
                    'level': 'Beginner'
                },
                {
                    'platform': 'Coursera',
                    'title': 'Python Programming Fundamentals',
                    'provider': 'Duke University',
                    'type': 'course',
                    'url': 'https://www.coursera.org/learn/python-programming',
                    'free': True,
                    'duration': '4 weeks',
                    'level': 'Beginner'
                }
            ],
            'machine learning': [
                {
                    'platform': 'Coursera',
                    'title': 'Machine Learning Course',
                    'provider': 'Stanford University',
                    'type': 'course',
                    'url': 'https://www.coursera.org/learn/machine-learning',
                    'free': True,
                    'duration': '11 weeks',
                    'level': 'Intermediate'
                },
                {
                    'platform': 'Coursera',
                    'title': 'Machine Learning Specialization',
                    'provider': 'DeepLearning.AI',
                    'type': 'specialization',
                    'url': 'https://www.coursera.org/specializations/machine-learning-introduction',
                    'free': False,
                    'duration': '3 months',
                    'level': 'Intermediate'
                }
            ],
            'data science': [
                {
                    'platform': 'Coursera',
                    'title': 'Data Science Specialization',
                    'provider': 'Johns Hopkins University',
                    'type': 'specialization',
                    'url': 'https://www.coursera.org/specializations/jhu-data-science',
                    'free': True,
                    'duration': '11 months',
                    'level': 'Intermediate'
                },
                {
                    'platform': 'Coursera',
                    'title': 'IBM Data Science Professional Certificate',
                    'provider': 'IBM',
                    'type': 'certificate',
                    'url': 'https://www.coursera.org/professional-certificates/ibm-data-science',
                    'free': False,
                    'duration': '12 months',
                    'level': 'Beginner'
                }
            ]
        }
        
        # Find matching courses
        matched_courses = []
        for key, courses in coursera_courses.items():
            # Whole phrase only: "data structures" is not "data science".
            if re.search(r'\b' + re.escape(key) + r'\b', topic_lower):
                matched_courses.extend(courses)
        
        # No curated course for this topic: point to Coursera's search rather
        # than unrelated Python courses.
        if not matched_courses:
            matched_courses = [{
                'platform': 'Coursera',
                'title': f'Search Coursera for "{topic}"',
                'provider': 'Coursera',
                'type': 'search',
                'url': f"https://www.coursera.org/search?query={quote_plus(topic)}",
                'free': False,
            }]
        
        return matched_courses[:max_results]

    async def search_khan_academy(self, topic: str, max_results: int = 5) -> List[Dict]:
        """Link to Khan Academy's search for the topic.

        Khan Academy has no public search API, so this is a search link rather
        than specific courses (it used to look like a course with a made-up rating).
        """
        if max_results <= 0:
            return []
        return [{
            'platform': 'Khan Academy',
            'title': f'Search Khan Academy for "{topic}"',
            'provider': 'Khan Academy',
            'type': 'search',
            'url': f"https://www.khanacademy.org/search?page_search_query={quote_plus(topic)}",
            'free': True,
        }]

    async def search_edx(self, topic: str, max_results: int = 5) -> List[Dict]:
        """Search edX courses"""
        if max_results <= 0:
            return []
        try:
            search_url = f"https://www.edx.org/search?q={quote_plus(topic)}"
            response = self.session.get(search_url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            courses = []
            course_cards = soup.find_all('div', class_='discovery-card')[:max_results]
            
            for card in course_cards:
                title_elem = card.find('h3')
                provider_elem = card.find('span', class_='partner-name')
                
                if title_elem:
                    link = card.find('a', href=True)
                    href = link['href'] if link else ''
                    url = href if href.startswith('http') else (f"https://www.edx.org{href}" if href else '')
                    course = {
                        'platform': 'edX',
                        'title': title_elem.get_text(strip=True),
                        'provider': provider_elem.get_text(strip=True) if provider_elem else 'Unknown',
                        'type': 'course',
                        'url': url,
                        'free': 'free' in card.get_text().lower()
                    }
                    courses.append(course)
            
            if courses:
                return courses
        except Exception as e:
            self.logger.warning(f"Failed to search edX: {e}")
        # edX renders its results with JavaScript, so usually there is nothing
        # to read here: link to the search instead.
        return [{
            'platform': 'edX',
            'title': f'Search edX for "{topic}"',
            'provider': 'edX',
            'type': 'search',
            'url': f"https://www.edx.org/search?q={quote_plus(topic)}",
            'free': False,
        }]
    
    async def search_all_platforms(self, topic: str, max_per_platform: int = 3) -> Dict[str, List[Dict]]:
        """Search every platform at once (the requests run in threads)."""
        def run(search):
            return asyncio.to_thread(lambda: asyncio.run(search(topic, max_per_platform)))

        names = ['coursera', 'khan_academy', 'edx']
        results = await asyncio.gather(run(self.search_coursera), run(self.search_khan_academy),
                                       run(self.search_edx), return_exceptions=True)
        return {name: [] if isinstance(r, Exception) else r for name, r in zip(names, results)}
