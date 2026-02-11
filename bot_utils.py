from telebot import types

def create_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_search = types.KeyboardButton("/search")
    btn_low = types.KeyboardButton("/low")
    btn_high = types.KeyboardButton("/high")
    btn_history = types.KeyboardButton("/history")
    btn_help = types.KeyboardButton("/help")
    markup.add(btn_search, btn_low, btn_high, btn_history, btn_help)
    return markup

def create_genres_keyboard(genres_list):
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for genre in genres_list:
        buttons.append(types.InlineKeyboardButton(genre['name'], callback_data=f"genre_{genre['id']}"))
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton("Any Genre", callback_data="genre_any"))
    return markup

def create_limit_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton("1", callback_data="limit_1"),
        types.InlineKeyboardButton("3", callback_data="limit_3"),
        types.InlineKeyboardButton("5", callback_data="limit_5"),
        types.InlineKeyboardButton("10", callback_data="limit_10")
    )
    return markup

def get_age_rating(movie_details):
    """Extract age rating from TMDb release dates info."""
    if not movie_details or 'release_dates' not in movie_details:
        return "N/A"
    
    results = movie_details['release_dates']['results']
    # Look for US or general ratings
    for res in results:
        if res['iso_3166_1'] in ['RU', 'US', 'GB']:
            for rd in res['release_dates']:
                if rd.get('certification'):
                    return rd['certification']
    return "N/A"

def format_movie_message(movie, genre_map=None, movie_details=None):
    title = movie.get('title', 'N/A')
    date = movie.get('release_date', 'N/A')
    year = date.split('-')[0] if '-' in date else 'N/A'
    rating = movie.get('vote_average', 'N/A')
    overview = movie.get('overview', 'No description available.')
    
    # Process genres
    genre_ids = movie.get('genre_ids', [])
    genres_str = "N/A"
    if genre_map:
        movie_genres = [genre_map.get(gid, "Unknown") for gid in genre_ids]
        genres_str = ", ".join(movie_genres)
    elif movie.get('genres'): # If it's a detail object
        genres_str = ", ".join([g['name'] for g in movie['genres']])

    # Age rating
    age_rating = "N/A"
    if movie_details:
        age_rating = get_age_rating(movie_details)
    
    if len(overview) > 300:
        overview = overview[:297] + "..."
        
    msg = (
        f"🎬 *{title}* ({year})\n"
        f"⭐ Rating: {rating}\n"
        f"🎭 Genres: {genres_str}\n"
        f"🔞 Age Rating: {age_rating}\n\n"
        f"📖 *Description:*\n{overview}\n\n"
        f"🔗 [More Info](https://www.themoviedb.org/movie/{movie.get('id')})"
    )
    return msg

def format_history_item(item):
    return (
        f"📅 `{item.timestamp.strftime('%Y-%m-%d %H:%M:%S')}`\n"
        f"🔹 Command: `{item.command}`\n"
        f"🔍 Query: `{item.query}`\n"
        f"📝 Result: {item.result_summary}\n"
        f"---"
    )
