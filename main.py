import logging
import sys
import os
from datetime import datetime
import config
from spiders.twitter_spider import TwitterSpider
from utils.database import TwitterDatabase

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'scraper_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

def validate_environment():
    """Validate essential environment variables."""
    required_vars = ['MONGODB_URI', 'TWITTER_URLS', 'SESSION_FILE_PATH']
    missing_vars = []
    
    for var in required_vars:
        if var == 'TWITTER_URLS' and not config.TWITTER_URLS:
            missing_vars.append(var)
        elif not getattr(config, var, None):
            missing_vars.append(var)
    
    if missing_vars:
        logging.error(f"FATAL: Missing required config: {', '.join(missing_vars)}")
        return False
    return True

def run_scrape_with_session():
    """Run a scraping session using the saved session file."""
    logging.info("Starting scrape session using saved cookies...")
    if not os.path.exists(config.SESSION_FILE_PATH):
        logging.error(f"Session file '{config.SESSION_FILE_PATH}' not found. Please choose option '2'.")
        return

    # The spider will run and clean up its own resources.
    spider = TwitterSpider()
    spider.scrape_multiple_tweets_with_session(config.TWITTER_URLS)
    
    # After the scrape is completely finished, show the final stats.
    print("\n--- Final Database Statistics ---")
    view_statistics()

def generate_new_session():
    """Run the manual login process to generate a new session file."""
    logging.info("Starting session generation process...")
    spider = TwitterSpider()
    spider.generate_session()
    print("\nSession generation process finished.")


def display_menu():
    """Display the new menu options."""
    print("\n" + "="*50)
    print("Twitter Comments Scraper (Session-Based)")
    print("="*50)
    print("1. Run Scrape (using saved session)")
    print("2. Generate New Login Session")
    print("3. View Scraping Statistics")
    print("4. Exit")
    print("="*50)

def view_statistics():
    """View scraping statistics by creating a temporary, self-contained connection."""
    spider = None
    try:
        spider = TwitterSpider()
        stats = spider.get_scraping_stats()
        print("\n" + "="*30)
        print("SCRAPING STATISTICS")
        print("="*30)
        print(f"Total tweets scraped: {stats.get('total_tweets_scraped', 0)}")
        print(f"Total comments collected: {stats.get('total_comments_collected', 0)}")
        print(f"Average comments per tweet: {stats.get('average_comments_per_tweet', 0):.2f}")
        print("="*30)
    except Exception as e:
        logging.error(f"Error viewing statistics: {e}")
    finally:
        if spider:
            spider.cleanup()

def main():
    """Main function with the new workflow."""
    print("Initializing Twitter Comments Scraper...")
    if not validate_environment():
        sys.exit(1)
    
    print(f"\nConfiguration loaded:")
    print(f"- URLs to scrape: {len(config.TWITTER_URLS)}")
    print(f"- Max comments per post: {config.MAX_COMMENTS_PER_POST}")
    print(f"- Session file: {config.SESSION_FILE_PATH}")
    
    while True:
        display_menu()
        try:
            choice = input("\nEnter your choice (1-4): ").strip()
            if choice == '1':
                run_scrape_with_session()
            elif choice == '2':
                generate_new_session()
            elif choice == '3':
                view_statistics()
            elif choice == '4':
                print("Goodbye!")
                sys.exit(0)
            else:
                print("Invalid choice. Please enter 1-4.")
        except KeyboardInterrupt:
            print("\n\nOperation interrupted by user.")
            sys.exit(0)
        except Exception as e:
            logging.error(f"Unexpected error in main loop: {e}")

if __name__ == "__main__":
    main()