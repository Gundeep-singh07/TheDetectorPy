from pymongo import MongoClient, TEXT
from datetime import datetime
import logging
import config

class TwitterDatabase:
    def __init__(self):
        try:
            self.client = MongoClient(config.MONGODB_URI)
            self.db = self.client[config.DATABASE_NAME]
            self.collection = self.db[config.COLLECTION_NAME]
            self.setup_indexes()
        except Exception as e:
            logging.error(f"Failed to connect to MongoDB: {e}")
            self.client = None

    def setup_indexes(self):
        """Create indexes for better query performance and to prevent duplicates."""
        try:
            # Unique index on comment_id to prevent duplicate comments
            self.collection.create_index("comment_id", unique=True)
            self.collection.create_index("tweet_id")
            logging.info("Database indexes checked/created successfully.")
        except Exception as e:
            logging.error(f"Error creating indexes: {e}")

    def insert_comments(self, comments_data):
        """Insert a list of comments, skipping duplicates."""
        if not comments_data:
            return 0
            
        inserted_count = 0
        for comment in comments_data:
            try:
                # Use update_one with upsert to insert if not exists
                self.collection.update_one(
                    {'comment_id': comment['comment_id']},
                    {'$setOnInsert': comment},
                    upsert=True
                )
                inserted_count += 1
            except Exception as e:
                # This will catch errors other than duplicate keys if any
                logging.error(f"Error inserting comment {comment.get('comment_id', '')}: {e}")
        return inserted_count
    
    def get_stats(self):
        """Get basic scraping statistics from the database."""
        if not self.client: return {}
        try:
            total_tweets = len(self.collection.distinct("tweet_url"))
            total_comments = self.collection.count_documents({})
            
            return {
                'total_tweets_scraped': total_tweets,
                'total_comments_collected': total_comments,
                'average_comments_per_tweet': total_comments / total_tweets if total_tweets > 0 else 0
            }
        except Exception as e:
            logging.error(f"Error getting stats from DB: {e}")
            return {}

    def close_connection(self):
        """Close database connection."""
        if self.client:
            self.client.close()