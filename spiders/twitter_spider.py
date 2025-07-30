

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import random
import logging
from datetime import datetime
import re
import pickle
import os
import config
from utils.database import TwitterDatabase
from utils.cleaner import TextCleaner

class TwitterSpider:
    def __init__(self):
        self.db = TwitterDatabase()
        self.cleaner = TextCleaner()
        self.driver = None

    # --- SETUP AND SESSION FUNCTIONS (UNCHANGED, THEY WORK) ---
    def setup_driver(self, headless=False):
        try:
            options = uc.ChromeOptions()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            if headless:
                options.add_argument('--headless=new')
            options.add_argument(f'--user-agent={random.choice(config.USER_AGENTS)}')
            options.add_argument('--window-size=1920,1080')
            self.driver = uc.Chrome(options=options)
            logging.info(f"Chrome driver setup successfully (Headless: {headless})")
            return True
        except Exception as e:
            logging.error(f"Failed to setup driver: {e}")
            return False

    def save_session(self):
        if not self.driver: return
        try:
            session_data = {'cookies': self.driver.get_cookies()}
            with open(config.SESSION_FILE_PATH, 'wb') as file:
                pickle.dump(session_data, file)
            logging.info(f"✅ Session data successfully saved to {config.SESSION_FILE_PATH}")
        except Exception as e:
            logging.error(f"Failed to save session data: {e}")

    def load_session(self):
        if not os.path.exists(config.SESSION_FILE_PATH): return False
        try:
            with open(config.SESSION_FILE_PATH, 'rb') as file:
                session_data = pickle.load(file)
            self.driver.get("https://x.com")
            for cookie in session_data['cookies']:
                if 'expiry' in cookie: del cookie['expiry']
                self.driver.add_cookie(cookie)
            self.driver.refresh()
            time.sleep(3)
            return True
        except Exception: return False
            
    def generate_session(self):
        if not self.setup_driver(headless=False): return
        try:
            self.driver.get("https://x.com/login")
            print("\n" + "="*60 + "\n>>> ACTION REQUIRED: Please log in to your account in the browser.\n>>> Once on the homepage, return here and PRESS ENTER.\n" + "="*60)
            input()
            self.save_session()
        finally:
            self.cleanup()

    def check_if_logged_in(self):
        try:
            WebDriverWait(self.driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[data-testid="AppTabBar_Home_Link"]')))
            logging.info("Login check successful. Session is active.")
            return True
        except TimeoutException:
            logging.error("Login check failed. Session might be expired or invalid.")
            return False

    def extract_tweet_id(self, url):
        match = re.search(r'/status/(\d+)', url)
        return match.group(1) if match else None
        
    def extract_simple_comment_data(self, element, main_tweet_id, main_tweet_url):
        try:
            if element.find_elements(By.CSS_SELECTOR, 'div[data-testid="placementTracking"]'): return None
            text = element.find_element(By.CSS_SELECTOR, '[data-testid="tweetText"]').text
            if not text: return None
            comment_id = f"comment_{int(time.time() * 1000)}_{random.randint(100, 999)}"
            user_data = element.find_element(By.CSS_SELECTOR, '[data-testid="User-Name"]')
            username = user_data.find_element(By.TAG_NAME, 'a').get_attribute('href').split('/')[-1]
            timestamp = element.find_element(By.TAG_NAME, 'time').get_attribute('datetime')
            return {
                'comment_id': comment_id, 'tweet_id': main_tweet_id, 'tweet_url': main_tweet_url,
                'author_username': username, 'text': self.cleaner.clean_comment_text(text),
                'timestamp': timestamp, 'scraped_at': datetime.now()
            }
        except (NoSuchElementException, TimeoutException): return None
        except Exception as e:
            logging.warning(f"Unexpected error extracting a comment: {e}")
            return None

    # --- THE FINAL, "GOD-MODE" SCRAPER ---
    def scrape_tweet_comments(self, tweet_url):
        main_tweet_id = self.extract_tweet_id(tweet_url)
        if not main_tweet_id: return []

        logging.info(f"Navigating to tweet: {tweet_url}")
        self.driver.get(tweet_url)

        try:
            WebDriverWait(self.driver, config.BROWSER_TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, f'//a[contains(@href, "/status/{main_tweet_id}")]')))
        except TimeoutException:
            logging.error(f"Failed to load the main tweet page for {tweet_url}")
            return []
        
        comments_data = []
        processed_elements = set()
        last_height = 0
        consecutive_stalls = 0
        max_stalls = 8 # Even more patient
        scroll_attempt = 0

        while len(comments_data) < config.MAX_COMMENTS_PER_POST and consecutive_stalls < max_stalls:
            # Scrape visible content
            visible_articles = self.driver.find_elements(By.XPATH, '//article[@data-testid="tweet"]')
            newly_found = 0
            for element in visible_articles:
                if element.id in processed_elements: continue
                processed_elements.add(element.id)
                comment = self.extract_simple_comment_data(element, main_tweet_id, tweet_url)
                if comment:
                    comments_data.append(comment)
                    newly_found += 1
            
            if newly_found > 0:
                logging.info(f"Scraped {newly_found} new comments. Total: {len(comments_data)}/{config.MAX_COMMENTS_PER_POST}")
            
            if len(comments_data) >= config.MAX_COMMENTS_PER_POST:
                logging.info("Target comment count reached.")
                break

            # --- AGGRESSIVE MULTI-STRATEGY SCROLLING ---
            scroll_attempt += 1
            logging.info(f"Performing scroll attempt #{scroll_attempt}...")
            if scroll_attempt % 3 == 0:
                # Strategy 1: Press PAGE_DOWN key
                logging.info("Scroll strategy: PAGE_DOWN")
                self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.PAGE_DOWN)
            elif scroll_attempt % 3 == 1:
                # Strategy 2: "Jiggle" the scroll
                logging.info("Scroll strategy: Jiggle")
                self.driver.execute_script("window.scrollBy(0, 1000);")
                time.sleep(0.5)
                self.driver.execute_script("window.scrollBy(0, -200);")
            else:
                # Strategy 3: Scroll to the absolute bottom
                logging.info("Scroll strategy: Scroll to bottom")
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

            # Wait for page to potentially load new content
            time.sleep(random.uniform(3, 5))

            # Check for stalls
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                consecutive_stalls += 1
                logging.info(f"Page height stall {consecutive_stalls}/{max_stalls}. Looking for 'Show more'...")
                try:
                    show_more_button = self.driver.find_element(By.XPATH, '//button[.//span[contains(text(), "Show more replies")]]')
                    self.driver.execute_script("arguments[0].click();", show_more_button)
                    logging.info(">>> Clicked 'Show more replies' button! Resetting stall count. <<<")
                    consecutive_stalls = 0
                    time.sleep(3) # Extra wait after click
                except NoSuchElementException:
                    logging.info("No 'Show more replies' button found.")
            else:
                consecutive_stalls = 0 # Reset if we see new content
            last_height = new_height
            
        if consecutive_stalls >= max_stalls:
            logging.warning("Stopping scroll due to reaching max stalls. The page may have no more comments.")

        logging.info(f"Finished scraping. Total comments extracted: {len(comments_data)}")
        return comments_data[:config.MAX_COMMENTS_PER_POST]

    def scrape_multiple_tweets_with_session(self, tweet_urls):
        if not self.setup_driver(headless=config.HEADLESS_MODE): return
        if not self.load_session(): self.cleanup(); return
        if not self.check_if_logged_in(): self.cleanup(); return

        try:
            total_inserted = 0
            for i, url in enumerate(tweet_urls):
                if i > 0:
                    delay = random.uniform(5, 10)
                    logging.info(f"Waiting {delay:.1f}s before next tweet...")
                    time.sleep(delay)
                comments_data = self.scrape_tweet_comments(url)
                if comments_data:
                    inserted = self.db.insert_comments(comments_data)
                    logging.info(f"✅ Inserted {inserted} comments for: {url}")
                    total_inserted += inserted
                else:
                    logging.warning(f"❌ No comments were extracted for: {url}")
            logging.info(f"🎉 Scraping completed. Total new comments inserted: {total_inserted}")
        except Exception as e:
            logging.error(f"A critical error occurred during scraping: {e}")
        finally:
            self.cleanup()
            
    def get_scraping_stats(self):
        # This function should be called from main.py which will handle the DB connection
        db = TwitterDatabase()
        stats = db.get_stats()
        db.close_connection()
        return stats

    def cleanup(self):
        if self.driver:
            try: self.driver.quit()
            except: pass
        if self.db:
            try: self.db.close_connection()
            except: pass