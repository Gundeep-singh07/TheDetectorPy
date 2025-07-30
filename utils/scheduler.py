import schedule
import time
import logging
from datetime import datetime
import config

class TwitterScrapeScheduler:
    def __init__(self, scraper_function):
        self.scraper_function = scraper_function
        self.is_running = False
        
    def setup_schedule(self):
        """Setup the scraping schedule"""
        interval = config.SCRAPE_INTERVAL_MINUTES
        schedule.every(interval).minutes.do(self.scheduled_scrape)
        logging.info(f"Scheduler set to run every {interval} minutes")
        
    def scheduled_scrape(self):
        """Execute scheduled scraping"""
        if self.is_running:
            logging.warning("Previous scraping job still running, skipping this iteration")
            return
            
        try:
            self.is_running = True
            logging.info(f"Starting scheduled scrape at {datetime.now()}")
            self.scraper_function()
            logging.info(f"Scheduled scrape completed at {datetime.now()}")
        except Exception as e:
            logging.error(f"Error in scheduled scrape: {e}")
        finally:
            self.is_running = False
    
    def run_once(self):
        """Run scraper once immediately"""
        logging.info("Running one-time scrape")
        self.scraper_function()
    
    def start_scheduler(self, run_immediately=True):
        """Start the scheduler"""
        self.setup_schedule()
        
        if run_immediately:
            self.run_once()
        
        logging.info("Scheduler started. Press Ctrl+C to stop.")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logging.info("Scheduler stopped by user")
        except Exception as e:
            logging.error(f"Scheduler error: {e}")
    
    def get_next_run_time(self):
        """Get next scheduled run time"""
        jobs = schedule.get_jobs()
        if jobs:
            return jobs[0].next_run
        return None