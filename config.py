

import os
from dotenv import load_dotenv

# This line loads the variables from your .env file
load_dotenv()

print("--- Loading config.py ---") # Debug print to confirm this file is running

# MongoDB Configuration
MONGODB_URI = os.getenv('MONGODB_URI')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'twitter_scraper')
COLLECTION_NAME = os.getenv('COLLECTION_NAME', 'comments')

# Twitter URLs to Scrape
TWITTER_URLS = [url.strip() for url in os.getenv('TWITTER_URLS', '').split(',') if url.strip()]

# ===================================================================
#  THIS IS THE CRITICAL LINE THAT WAS MISSING OR INCORRECT BEFORE
# ===================================================================
SESSION_FILE_PATH = os.getenv('SESSION_FILE_PATH')

# Optional Scraping Settings
MAX_COMMENTS_PER_POST = int(os.getenv('MAX_COMMENTS_PER_POST', 100))
HEADLESS_MODE = os.getenv('HEADLESS_MODE', 'False').lower() == 'true'

# Browser & Timeout Configuration
BROWSER_TIMEOUT = 20
LOGIN_TIMEOUT = 30 

# User Agents for rotation
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
]

# --- Second debug print to confirm the variable has been loaded ---
print(f"SESSION_FILE_PATH loaded in config: {SESSION_FILE_PATH}")
print("--- Finished loading config.py ---")