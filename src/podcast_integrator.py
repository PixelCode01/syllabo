import re
from typing import Dict, List
import xml.etree.ElementTree as ET

import requests

from .logger import SyllaboLogger

ITUNES_SEARCH_URL = 'https://itunes.apple.com/search'
ARXIV_API_URL = 'https://export.arxiv.org/api/query'
REQUEST_TIMEOUT = 15
ATOM = '{http://www.w3.org/2005/Atom}'


def _shorten(text: str, limit: int) -> str:
    text = ' '.join((text or '').split())
    return text[:limit] + '...' if len(text) > limit else text


def _format_duration(millis) -> str:
    if not isinstance(millis, (int, float)) or millis <= 0:
        return 'Unknown'
    minutes = round(millis / 60000)
    return f"{minutes // 60}h {minutes % 60}m" if minutes >= 60 else f"{minutes} min"


def parse_itunes_episode(item: Dict) -> Dict:
    """Turn one iTunes Search API episode result into Syllabo's resource format."""
    return {
        'type': 'podcast',
        'title': item.get('trackName', ''),
        'description': _shorten(item.get('shortDescription') or item.get('description', ''), 200),
        'podcast_name': item.get('collectionName', ''),
        'url': item.get('trackViewUrl') or item.get('episodeUrl') or item.get('collectionViewUrl', ''),
        'published': (item.get('releaseDate') or 'Unknown')[:10],
        'duration': _format_duration(item.get('trackTimeMillis')),
    }


def parse_arxiv_feed(xml_bytes: bytes) -> List[Dict]:
    """Parse the Atom feed returned by the arXiv API."""
    root = ET.fromstring(xml_bytes)
    papers = []
    for entry in root.findall(f'{ATOM}entry'):
        title = ' '.join((entry.findtext(f'{ATOM}title') or '').split())
        if not title:
            continue
        authors = [a.findtext(f'{ATOM}name', '') for a in entry.findall(f'{ATOM}author')]
        papers.append({
            'type': 'academic_paper',
            'title': title,
            'description': _shorten(entry.findtext(f'{ATOM}summary', ''), 300),
            'authors': ', '.join(a for a in authors if a),
            'url': (entry.findtext(f'{ATOM}id') or '').strip(),
            'source': 'arXiv',
            'difficulty': 'advanced',
        })
    return papers

class PodcastIntegrator:
    """Podcast episodes (iTunes Search API) and papers (arXiv API). Neither needs a key."""

    def __init__(self):
        self.logger = SyllaboLogger("podcast_integrator")
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'syllabo (https://github.com/PixelCode01/syllabo)'})

    def search_podcasts(self, topic: str, max_results: int = 5) -> List[Dict]:
        """Podcast episodes about a topic. Returns [] if the request fails."""
        if max_results < 1:
            return []
        try:
            response = self.session.get(
                ITUNES_SEARCH_URL,
                params={
                    'term': topic,
                    'media': 'podcast',
                    'entity': 'podcastEpisode',
                    # iTunes matches loosely, so ask for more and filter below
                    'limit': max_results * 5,
                },
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            results = response.json().get('results', [])
        except (requests.RequestException, ValueError) as e:
            self.logger.error(f"Podcast search failed: {e}")
            return []

        words = {w for w in re.findall(r'[a-z0-9+#]+', topic.lower()) if len(w) > 3 or not w.isalpha()}
        episodes, seen = [], set()
        for item in results:
            if not item.get('trackName'):
                continue
            text = f"{item.get('trackName', '')} {item.get('shortDescription') or item.get('description', '')}".lower()
            if words and not any(w in text for w in words):
                continue
            episode = parse_itunes_episode(item)
            if episode['title'].lower() in seen:
                continue
            seen.add(episode['title'].lower())
            episodes.append(episode)
        return episodes[:max_results]

    def search_papers(self, topic: str, max_results: int = 5) -> List[Dict]:
        """arXiv papers about a topic. Returns [] if the request fails."""
        if max_results < 1:
            return []
        try:
            response = self.session.get(
                ARXIV_API_URL,
                params={'search_query': f'all:{topic}', 'start': 0, 'max_results': max_results},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return parse_arxiv_feed(response.content)
        except (requests.RequestException, ET.ParseError) as e:
            self.logger.error(f"arXiv search failed: {e}")
            return []
