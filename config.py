import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Bot Token
BOT_TOKEN = os.getenv("BOT_TOKEN")

# TMDb API Config
TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"

# Database Config
DB_NAME = "bot_history.db"

# Default settings
DEFAULT_SEARCH_LIMIT = 5

# Validation
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is not set in environment variables.")
if not TMDB_API_KEY:
    raise ValueError("TMDB_API_KEY is not set in environment variables.")
