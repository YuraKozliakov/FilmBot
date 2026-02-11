import os
import requests
from dotenv import load_dotenv

load_dotenv()

def test_tmdb_connection():
    api_key = os.getenv("TMDB_API_KEY")
    if not api_key:
        print("❌ TMDB_API_KEY is not set.")
        return

    url = f"https://api.themoviedb.org/3/movie/popular?api_key={api_key}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        print("✅ TMDb API connection successful!")
        print(f"Sample data: Found {len(data.get('results', []))} popular movies.")
    except Exception as e:
        print(f"❌ TMDb API connection failed: {e}")

if __name__ == "__main__":
    test_tmdb_connection()
