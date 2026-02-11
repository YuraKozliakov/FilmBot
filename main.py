from telebot import TeleBot
from config import BOT_TOKEN
from database import initialize_dbpyth
from handlers import register_handlers
from loguru import logger
import sys

# Configure logging
logger.remove()
logger.add(sys.stderr, format="<green>{time}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>")
logger.add("bot.log", rotation="10 MB", retention="10 days", level="INFO")

def main():
    logger.info("Starting Movie Search Bot...")
    
    # Initialize database
    try:
        initialize_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return

    # Initialize bot
    bot = TeleBot(BOT_TOKEN)
    
    # Register handlers
    register_handlers(bot)
    
    # Start polling
    logger.info("Bot is now polling...")
    try:
        bot.infinity_polling()
    except Exception as e:
        logger.error(f"Bot polling crashed: {e}")

if __name__ == "__main__":
    main()
