from telebot import TeleBot, types
from api_client import TMDBClient
from database import save_user, add_history, get_user_history
from bot_utils import (
    create_main_keyboard, format_movie_message, format_history_item,
    create_genres_keyboard, create_limit_keyboard
)
from config import DEFAULT_SEARCH_LIMIT
from loguru import logger
import json

tmdb = TMDBClient()
user_states = {} # Simple state storage: {chat_id: {'query': str, 'genre': int, 'limit': int}}

# Prefetch genre map
genre_map = {}
try:
    data = tmdb.get_genres()
    if data and 'genres' in data:
        genre_map = {g['id']: g['name'] for g in data['genres']}
        logger.info(f"Loaded {len(genre_map)} genres.")
except Exception as e:
    logger.error(f"Failed to prefetch genres: {e}")

def register_handlers(bot: TeleBot):
    
    @bot.message_handler(commands=['start', 'hello-world'])
    def send_welcome(message):
        save_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name
        )
        welcome_text = (
            "👋 Hello! I am your Movie Search Bot.\n\n"
            "I can help you find movies, see top-rated ones, and keep track of your search history.\n\n"
            "Use the buttons or commands below to get started!"
        )
        bot.send_message(message.chat.id, welcome_text, reply_markup=create_main_keyboard())

    @bot.message_handler(commands=['help'])
    def send_help(message):
        help_text = (
            "📖 *Available Commands:*\n\n"
            "/search - Search for a movie (Name -> Genre -> Limit)\n"
            "/low - View movies with low ratings\n"
            "/high - View top rated movies\n"
            "/history - View your search history\n"
            "/help - Show this help message"
        )
        bot.send_message(message.chat.id, help_text, parse_mode='Markdown')

    @bot.message_handler(commands=['search'])
    def search_start(message):
        msg = bot.send_message(message.chat.id, "🔍 Phase 1/3: Please enter the title of the movie:")
        bot.register_next_step_handler(msg, process_search_title)

    def process_search_title(message):
        if not message.text:
            bot.send_message(message.chat.id, "❌ Please send a text query.")
            return
        
        user_states[message.chat.id] = {'query': message.text}
        
        # Phase 2: Genre
        genres_data = tmdb.get_genres()
        if genres_data and 'genres' in genres_data:
            # Show top 10 genres for brevity
            bot.send_message(
                message.chat.id, 
                "🎭 Phase 2/3: Select a genre filter:", 
                reply_markup=create_genres_keyboard(genres_data['genres'][:10])
            )
        else:
            bot.send_message(message.chat.id, "❌ Error fetching genres. Try /search again.")

    @bot.callback_query_handler(func=lambda call: call.data.startswith('genre_'))
    def handle_genre_callback(call):
        chat_id = call.message.chat.id
        if chat_id not in user_states:
            bot.answer_callback_query(call.id, "Session expired. Start /search again.")
            return

        genre_id = call.data.split('_')[1]
        user_states[chat_id]['genre'] = None if genre_id == 'any' else int(genre_id)
        
        bot.edit_message_text(
            f"✅ Selected genre: {genre_map.get(int(genre_id), 'Any') if genre_id != 'any' else 'Any'}",
            chat_id, call.message.message_id
        )
        
        bot.send_message(chat_id, "🔢 Phase 3/3: How many results do you want to see?", reply_markup=create_limit_keyboard())

    @bot.callback_query_handler(func=lambda call: call.data.startswith('limit_'))
    def handle_limit_callback(call):
        chat_id = call.message.chat.id
        if chat_id not in user_states:
            bot.answer_callback_query(call.id, "Session expired. Start /search again.")
            return

        limit = int(call.data.split('_')[1])
        user_states[chat_id]['limit'] = limit
        
        state = user_states[chat_id]
        bot.edit_message_text(f"🚀 Searching for '{state['query']}' (Limit: {limit})...", chat_id, call.message.message_id)
        
        execute_search(call.message, state['query'], state['genre'], limit)
        del user_states[chat_id] # Clear state

    def execute_search(message, query, genre_id, limit):
        results = tmdb.search_movie(query)
        user = save_user(message.chat.id, None, None) # Placeholder name update
        
        if results and results.get('results'):
            movies = results['results']
            # Apply genre filter if selected
            if genre_id:
                movies = [m for m in movies if genre_id in m.get('genre_ids', [])]
            
            movies = movies[:limit]
            
            if not movies:
                bot.send_message(message.chat.id, "😔 No movies found with that genre in the results.")
                add_history(user, "/search", query, "No results (filtered).")
                return

            # Create summary with movie titles
            movie_titles = [m.get('title', 'Unknown') for m in movies]
            # Prepare history data: list of full movie cards
            history_data = []
            for movie in movies:
                details = tmdb.get_movie_details(movie['id'])
                msg_text = format_movie_message(movie, genre_map=genre_map, movie_details=details)
                poster_path = movie.get('poster_path')
                poster_url = tmdb.get_image_url(poster_path) if poster_path else None
                
                history_data.append({
                    'text': msg_text,
                    'poster': poster_url,
                    'movie_id': movie['id']
                })
                
                if poster_url:
                    bot.send_photo(message.chat.id, poster_url, caption=msg_text, parse_mode='Markdown')
                else:
                    bot.send_message(message.chat.id, msg_text, parse_mode='Markdown')
            
            add_history(user, "/search", query, json.dumps(history_data))
        else:
            add_history(user, "/search", query, json.dumps([{"text": "😔 No results found.", "poster": None}]))
            bot.send_message(message.chat.id, "😔 Sorry, I couldn't find any movies matching that title.")

    @bot.message_handler(commands=['high'])
    def high_rating_movies(message):
        bot.send_message(message.chat.id, "⭐ Fetching top rated movies...")
        results = tmdb.get_top_rated()
        user = save_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
        
        if results and results.get('results'):
            movies = results['results'][:DEFAULT_SEARCH_LIMIT]
            history_data = []
            for movie in movies:
                details = tmdb.get_movie_details(movie['id'])
                msg_text = format_movie_message(movie, genre_map=genre_map, movie_details=details)
                poster_path = movie.get('poster_path')
                poster_url = tmdb.get_image_url(poster_path) if poster_path else None
                
                history_data.append({
                    'text': msg_text,
                    'poster': poster_url,
                    'movie_id': movie['id']
                })
                
                if poster_url:
                    bot.send_photo(message.chat.id, poster_url, caption=msg_text, parse_mode='Markdown')
                else:
                    bot.send_message(message.chat.id, msg_text, parse_mode='Markdown')
            
            add_history(user, "/high", None, json.dumps(history_data))
        else:
            bot.send_message(message.chat.id, "❌ Failed to fetch top rated movies.")

    @bot.message_handler(commands=['low'])
    def low_rating_movies(message):
        bot.send_message(message.chat.id, "🍿 Fetching now playing movies...")
        results = tmdb.get_now_playing()
        user = save_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
        
        if results and results.get('results'):
            movies = sorted(results['results'], key=lambda x: x.get('vote_average', 0))[:DEFAULT_SEARCH_LIMIT]
            history_data = []
            for movie in movies:
                details = tmdb.get_movie_details(movie['id'])
                msg_text = format_movie_message(movie, genre_map=genre_map, movie_details=details)
                poster_path = movie.get('poster_path')
                poster_url = tmdb.get_image_url(poster_path) if poster_path else None
                
                history_data.append({
                    'text': msg_text,
                    'poster': poster_url,
                    'movie_id': movie['id']
                })
                
                if poster_url:
                    bot.send_photo(message.chat.id, poster_url, caption=msg_text, parse_mode='Markdown')
                else:
                    bot.send_message(message.chat.id, msg_text, parse_mode='Markdown')
            
            add_history(user, "/low", None, json.dumps(history_data))
        else:
            bot.send_message(message.chat.id, "❌ Failed to fetch now playing movies.")

    @bot.message_handler(commands=['history'])
    def show_history(message):
        user = save_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
        history = get_user_history(user, limit=5) # Reduced limit since each item sends photos
        if history:
            bot.send_message(message.chat.id, "📜 *Your Search History (replay):*", parse_mode='Markdown')
            for item in history:
                bot.send_message(message.chat.id, f"📅 `{item.timestamp.strftime('%Y-%m-%d %H:%M:%S')}`\n🔹 Command: `{item.command}`\n🔍 Query: `{item.query}`", parse_mode='Markdown')
                try:
                    cards = json.loads(item.result_summary)
                    if isinstance(cards, list):
                        for card in cards:
                            if card.get('poster'):
                                bot.send_photo(message.chat.id, card['poster'], caption=card['text'], parse_mode='Markdown')
                            else:
                                bot.send_message(message.chat.id, card['text'], parse_mode='Markdown')
                    else:
                        bot.send_message(message.chat.id, item.result_summary)
                except Exception:
                    # Fallback for old history items
                    bot.send_message(message.chat.id, item.result_summary)
                
                bot.send_message(message.chat.id, "---")
        else:
            bot.send_message(message.chat.id, "📜 Your history is empty.")

    @bot.message_handler(func=lambda message: True)
    def unknown_message(message):
        bot.reply_to(message, "❓ I don't understand this command. Use /help to see available commands.", reply_markup=create_main_keyboard())
