import requests
from config import TMDB_API_KEY, TMDB_BASE_URL, TMDB_IMAGE_BASE_URL
from loguru import logger

class TMDBClient:
    def __init__(self):
        self.api_key = TMDB_API_KEY
        self.base_url = TMDB_BASE_URL
        self.headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        } if len(self.api_key) > 50 else {} # TMDb supports both Key and Token

    def _get(self, endpoint, params=None):
        if not params:
            params = {}
        
        # If it's a standard API key (v3), add it as a param
        if len(self.api_key) < 50:
            params['api_key'] = self.api_key
            
        url = f"{self.base_url}/{endpoint}"
        try:
            response = requests.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API Request failed: {e}")
            return None

    def search_movie(self, query):
        """Search for a movie by title."""
        return self._get("search/movie", {"query": query})

    def get_genres(self):
        """Get list of movie genres."""
        return self._get("genre/movie/list")

    def get_top_rated(self, page=1):
        """Get top rated movies."""
        return self._get("movie/top_rated", {"page": page})

    def get_now_playing(self, page=1):
        """Get now playing movies."""
        return self._get("movie/now_playing", {"page": page})

    def get_movie_details(self, movie_id):
        """Get detailed information for a movie including certification."""
        return self._get(f"movie/{movie_id}", {"append_to_response": "release_dates"})

    def get_image_url(self, path):
        if not path:
            return None
        return f"{TMDB_IMAGE_BASE_URL}{path}"
