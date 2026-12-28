import re
import requests
from typing import List, Dict, Optional
from urllib.parse import quote_plus
import json
import time
from .logger import SyllaboLogger

try:
    from youtube_transcript_api import YouTubeTranscriptApi
    TRANSCRIPT_AVAILABLE = True
except ImportError: 
    TRANSCRIPT_AVAILABLE = False

class YouTubeClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.logger = SyllaboLogger("youtube_client")
        self.failed_lookups = 0  # detail, comment and playlist requests that failed
        self.video_cache = {}  # Cache for video details
        self.search_cache = {}  # Cache for search results
    
    async def search_videos(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search YouTube videos with optimized educational queries"""
        try:
            # Create multiple optimized search queries for better results
            search_queries = self._generate_optimized_queries(query)
            all_videos = []
            
            for search_query in search_queries[:2]:  # Limit to 2 best queries
                encoded_query = quote_plus(search_query)
                search_url = f"https://www.youtube.com/results?search_query={encoded_query}&sp=EgIQAQ%253D%253D"  # Filter for videos only
                
                response = self.session.get(search_url, timeout=15)
                response.raise_for_status()
                
                videos = self._extract_videos_from_search(response.text, max_results)
                all_videos.extend(videos)
                
                if len(all_videos) >= max_results * 2:  # Get extra for better filtering
                    break
            
            # Remove duplicates and get video details efficiently
            unique_videos = self._remove_duplicate_videos(all_videos)
            
            # Get details for top videos only (faster processing)
            top_videos = unique_videos[:max_results * 2]
            for video in top_videos:
                video_details = self._get_video_details_fast(video['id'])
                video.update(video_details)
            
            # Rank videos by educational quality
            ranked_videos = self._rank_educational_videos(top_videos, query)
            
            return ranked_videos[:max_results]
            
        except Exception as e:
            # No made-up results: an empty list lets callers say nothing was found.
            print(f"Couldn't search YouTube right now ({e}). Check your connection and try again.")
            return []
    
    async def search_playlists(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search YouTube playlists using web scraping"""
        try:
            search_query = f"{query} playlist course tutorial series"
            encoded_query = quote_plus(search_query)
            search_url = f"https://www.youtube.com/results?search_query={encoded_query}&sp=EgIQAw%253D%253D"  # Filter for playlists
            
            response = self.session.get(search_url, timeout=15)
            response.raise_for_status()
            
            playlists = self._extract_playlists_from_search(response.text, max_results)
            
            for playlist in playlists:
                playlist_details = self._get_playlist_details(playlist['id'])
                playlist.update(playlist_details)
                time.sleep(0.5)  # Rate limiting
            
            return playlists[:max_results]
            
        except Exception as e:
            print(f"Couldn't search YouTube playlists right now ({e}).")
            return []
    
    def _extract_videos_from_search(self, html_content: str, max_results: int) -> List[Dict]:
        """Extract video information from YouTube search results"""
        videos = []
        
        # Find the initial data script tag
        script_pattern = r'var ytInitialData = ({.*?});'
        match = re.search(script_pattern, html_content)
        
        if not match:
            return videos
        
        try:
            data = json.loads(match.group(1))
            
            # Navigate through the YouTube data structure
            contents = data.get('contents', {}).get('twoColumnSearchResultsRenderer', {}).get('primaryContents', {}).get('sectionListRenderer', {}).get('contents', [])
            
            for section in contents:
                items = section.get('itemSectionRenderer', {}).get('contents', [])
                
                for item in items:
                    if 'videoRenderer' in item:
                        video_data = item['videoRenderer']
                        
                        video_id = video_data.get('videoId')
                        if not video_id:
                            continue
                        
                        title_runs = video_data.get('title', {}).get('runs') or [{}]
                        title = title_runs[0].get('text', 'Unknown Title')
                        
                        owner_runs = video_data.get('ownerText', {}).get('runs') or [{}]
                        channel = owner_runs[0].get('text', 'Unknown Channel')
                        
                        description_snippets = video_data.get('detailedMetadataSnippets', [])
                        description = ''
                        if description_snippets:
                            desc_runs = description_snippets[0].get('snippetText', {}).get('runs', [])
                            description = ''.join([run.get('text', '') for run in desc_runs])
                        
                        thumbnails = video_data.get('thumbnail', {}).get('thumbnails', [])
                        thumbnail = thumbnails[-1].get('url', '') if thumbnails else ''
                        
                        published_time = video_data.get('publishedTimeText', {}).get('simpleText', '')
                        
                        videos.append({
                            'id': video_id,
                            'title': title,
                            'channel': channel,
                            'description': description,
                            'published_at': published_time,
                            'thumbnail': thumbnail,
                            'view_count': 0,
                            'like_count': 0,
                            'duration': '0:00'
                        })
                        
                        if len(videos) >= max_results:
                            break
                
                if len(videos) >= max_results:
                    break
        
        except Exception as e:
            print(f"Error parsing search results: {e}")
        
        return videos
    
    def _get_video_details(self, video_id: str) -> Dict:
        """Get additional video details by scraping the video page"""
        try:
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            response = self.session.get(video_url, timeout=15)
            response.raise_for_status()
            
            # Extract view count and other details
            view_pattern = r'"viewCount":"(\d+)"'
            view_match = re.search(view_pattern, response.text)
            view_count = int(view_match.group(1)) if view_match else 0
            
            # Extract like count
            like_pattern = r'"defaultText":{"accessibility":{"accessibilityData":{"label":"(\d+(?:,\d+)*) likes"'
            like_match = re.search(like_pattern, response.text)
            like_count = 0
            if like_match:
                like_count = int(like_match.group(1).replace(',', ''))
            
            # Extract duration
            duration_pattern = r'"lengthSeconds":"(\d+)"'
            duration_match = re.search(duration_pattern, response.text)
            duration = "0:00"
            if duration_match:
                seconds = int(duration_match.group(1))
                minutes = seconds // 60
                seconds = seconds % 60
                if minutes >= 60:
                    hours = minutes // 60
                    minutes = minutes % 60
                    duration = f"{hours}:{minutes:02d}:{seconds:02d}"
                else:
                    duration = f"{minutes}:{seconds:02d}"
            
            return {
                'view_count': view_count,
                'like_count': like_count,
                'duration': duration
            }
            
        except Exception as e:
            self.failed_lookups += 1
            self.logger.debug(f"Error getting video details for {video_id}: {e}")
            return {
                'view_count': 0,
                'like_count': 0,
                'duration': '0:00'
            }

    def get_transcript(self, video_id: str) -> Optional[str]:
        """Get video transcript using youtube-transcript-api"""
        if not TRANSCRIPT_AVAILABLE:
            return None
        
        try:
            transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['en', 'en-US'])
            return ' '.join([entry['text'] for entry in transcript_list])
        except:
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                return ' '.join([entry['text'] for entry in transcript_list])
            except:
                return None
    
    def get_comments(self, video_id: str, max_results: int = 20) -> List[str]:
        """Get video comments by scraping (limited functionality)"""
        try:
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            response = self.session.get(video_url, timeout=15)
            response.raise_for_status()
            
            # Extract comments from the page (this is limited due to dynamic loading)
            comments = []
            
            # Look for initial comments in the page source
            comment_pattern = r'"content":"([^"]+)".*?"authorText"'
            matches = re.findall(comment_pattern, response.text)
            
            for match in matches[:max_results]:
                # Clean up the comment text
                comment = match.replace('\\n', ' ').replace('\\', '')
                if len(comment) > 20 and not comment.startswith('http'):
                    comments.append(comment)
            
            # If no comments found, return empty list (more realistic)
            if not comments:
                comments = []
            
            return comments[:max_results]
            
        except Exception as e:
            self.failed_lookups += 1
            self.logger.debug(f"Error getting comments for {video_id}: {e}")
            return []  # Return empty list instead of fake comments
    
    def _generate_optimized_queries(self, query: str) -> List[str]:
        """Generate optimized search queries for educational content"""
        base_query = query.lower().strip()
        
        # Educational keywords that improve search quality
        educational_terms = [
            "tutorial", "explained", "course", "lecture", "learn", 
            "beginner", "complete guide", "step by step", "fundamentals"
        ]
        
        # Quality indicators
        quality_terms = [
            "2024", "2023", "comprehensive", "complete", "full course"
        ]
        
        queries = []
        
        # Primary query with educational focus
        queries.append(f"{base_query} tutorial explained")
        
        # Course-focused query
        queries.append(f"{base_query} complete course beginner")
        
        # Lecture-style query
        queries.append(f"{base_query} lecture fundamentals")
        
        # Recent content query
        queries.append(f"{base_query} 2024 tutorial")
        
        return queries
    
    def _remove_duplicate_videos(self, videos: List[Dict]) -> List[Dict]:
        """Remove duplicate videos based on ID and title similarity"""
        seen_ids = set()
        seen_titles = set()
        unique_videos = []
        
        for video in videos:
            video_id = video.get('id', '')
            title = video.get('title', '').lower()
            
            # Skip if we've seen this ID
            if video_id in seen_ids:
                continue
            
            # Skip if we've seen a very similar title
            title_words = set(title.split())
            is_duplicate = False
            
            for seen_title in seen_titles:
                seen_words = set(seen_title.split())
                union = title_words.union(seen_words)
                if union and len(title_words.intersection(seen_words)) / len(union) > 0.8:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                seen_ids.add(video_id)
                seen_titles.add(title)
                unique_videos.append(video)
        
        return unique_videos
    
    def _get_video_details_fast(self, video_id: str) -> Dict:
        """Get video details with caching for faster processing"""
        if video_id in self.video_cache:
            return self.video_cache[video_id]
        
        details = self._get_video_details(video_id)
        self.video_cache[video_id] = details
        return details
    
    def _rank_educational_videos(self, videos: List[Dict], query: str) -> List[Dict]:
        """Rank videos by educational quality and relevance"""
        query_words = set(query.lower().split())
        
        for video in videos:
            score = 0
            title = video.get('title', '').lower()
            channel = video.get('channel', '').lower()
            description = video.get('description', '').lower()
            view_count = video.get('view_count', 0)
            duration = video.get('duration', '0:00')
            
            # Title relevance (most important)
            title_words = set(title.split())
            title_overlap = len(query_words.intersection(title_words))
            score += title_overlap * 10
            
            # Educational keywords in title
            educational_keywords = ['tutorial', 'course', 'learn', 'explained', 'guide', 'lecture', 'fundamentals']
            for keyword in educational_keywords:
                if keyword in title:
                    score += 5
            
            # Quality indicators
            quality_keywords = ['complete', 'comprehensive', 'full', 'beginner', 'step by step']
            for keyword in quality_keywords:
                if keyword in title:
                    score += 3
            
            # Channel credibility (educational channels)
            educational_channels = [
                'khan academy', 'mit', 'stanford', 'harvard', 'coursera', 'edx',
                'freecodecamp', 'programming with mosh', 'traversy media', 
                'the net ninja', 'academind', 'corey schafer'
            ]
            for edu_channel in educational_channels:
                if edu_channel in channel:
                    score += 15
                    break
            
            # View count (balanced - not too low, not too high)
            if isinstance(view_count, (int, float)):
                if 10000 <= view_count <= 1000000:
                    score += 5
                elif view_count > 1000000:
                    score += 3
            
            # Duration preference (10-60 minutes is ideal for tutorials)
            try:
                duration_parts = duration.split(':')
                if len(duration_parts) >= 2:
                    minutes = int(duration_parts[-2])
                    if 10 <= minutes <= 60:
                        score += 5
                    elif 5 <= minutes <= 90:
                        score += 3
            except:
                pass
            
            # Avoid very short or very long videos
            if 'shorts' in title or duration.startswith('0:0'):
                score -= 10
            
            # Recent content bonus
            if any(year in title for year in ['2024', '2023']):
                score += 2
            
            video['educational_score'] = score
        
        # Sort by educational score (descending)
        return sorted(videos, key=lambda x: x.get('educational_score', 0), reverse=True)
    def _extract_playlists_from_search(self, html_content: str, max_results: int) -> List[Dict]:
        """Extract playlist information from YouTube search results"""
        playlists = []
        
        # Find the initial data script tag
        script_pattern = r'var ytInitialData = ({.*?});'
        match = re.search(script_pattern, html_content)
        
        if not match:
            return playlists
        
        try:
            data = json.loads(match.group(1))
            
            # Navigate through the YouTube data structure for playlists
            contents = data.get('contents', {}).get('twoColumnSearchResultsRenderer', {}).get('primaryContents', {}).get('sectionListRenderer', {}).get('contents', [])
            
            for section in contents:
                items = section.get('itemSectionRenderer', {}).get('contents', [])
                
                for item in items:
                    if 'playlistRenderer' in item:
                        playlist_data = item['playlistRenderer']
                        
                        playlist_id = playlist_data.get('playlistId')
                        if not playlist_id:
                            continue
                        
                        title = playlist_data.get('title', {}).get('simpleText', 'Unknown Playlist')
                        
                        channel_runs = playlist_data.get('shortBylineText', {}).get('runs') or [{}]
                        channel = channel_runs[0].get('text', 'Unknown Channel')
                        
                        video_count_text = playlist_data.get('videoCountText', {}).get('simpleText', '0 videos')
                        video_count = 0
                        count_match = re.search(r'(\d+)', video_count_text)
                        if count_match:
                            video_count = int(count_match.group(1))
                        
                        thumbnails = playlist_data.get('thumbnailRenderer', {}).get('playlistVideoThumbnailRenderer', {}).get('thumbnail', {}).get('thumbnails', [])
                        thumbnail = thumbnails[-1].get('url', '') if thumbnails else ''
                        
                        playlists.append({
                            'id': playlist_id,
                            'title': title,
                            'channel': channel,
                            'video_count': video_count,
                            'thumbnail': thumbnail,
                            'type': 'playlist'
                        })
                        
                        if len(playlists) >= max_results:
                            break
                
                if len(playlists) >= max_results:
                    break
        
        except Exception as e:
            print(f"Error parsing playlist search results: {e}")
        
        return playlists
    
    def _get_playlist_details(self, playlist_id: str) -> Dict:
        """Get additional playlist details by scraping the playlist page"""
        try:
            playlist_url = f"https://www.youtube.com/playlist?list={playlist_id}"
            response = self.session.get(playlist_url, timeout=15)
            response.raise_for_status()
            
            # Extract view count and other details
            view_pattern = r'"stats":\[{"runs":\[{"text":"(\d+(?:,\d+)*)"}'
            view_match = re.search(view_pattern, response.text)
            total_views = 0
            if view_match:
                total_views = int(view_match.group(1).replace(',', ''))
            
            # Extract description
            description_pattern = r'"description":{"simpleText":"([^"]*)"'
            description_match = re.search(description_pattern, response.text)
            description = description_match.group(1) if description_match else ""
            
            # Extract last updated info
            updated_pattern = r'"lastModified":"([^"]*)"'
            updated_match = re.search(updated_pattern, response.text)
            last_updated = updated_match.group(1) if updated_match else "Recently"
            
            return {
                'total_views': total_views,
                'description': description,
                'last_updated': last_updated,
                'url': f"https://www.youtube.com/playlist?list={playlist_id}"
            }
            
        except Exception as e:
            self.failed_lookups += 1
            self.logger.debug(f"Error getting playlist details for {playlist_id}: {e}")
            return {
                'total_views': 0,
                'description': "",
                'last_updated': "Recently",
                'url': f"https://www.youtube.com/playlist?list={playlist_id}"
            }
    
    async def test_connection(self) -> bool:
        """Test YouTube API connection"""
        try:
            # Try a simple search to test the connection
            test_videos = await self.search_videos("test", 1)
            return len(test_videos) > 0
        except Exception as e:
            self.logger.error(f"YouTube connection test failed: {e}")
            return False