import re
from datetime import datetime
import logging

class TextCleaner:
    def __init__(self):
        # Patterns for cleaning
        self.url_pattern = re.compile(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+')
        self.mention_pattern = re.compile(r'@\w+')
        self.hashtag_pattern = re.compile(r'#\w+')
        self.emoji_pattern = re.compile(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF\U00002702-\U000027B0\U000024C2-\U0001F251]+')
        self.extra_whitespace_pattern = re.compile(r'\s+')
        
    def clean_comment_text(self, text):
        """Clean and normalize comment text"""
        if not text:
            return ""
            
        # Convert to string and strip
        text = str(text).strip()
        
        # Remove extra whitespace
        text = self.extra_whitespace_pattern.sub(' ', text)
        
        return text
    
    def extract_mentions(self, text):
        """Extract mentions from text"""
        if not text:
            return []
        return [mention[1:] for mention in self.mention_pattern.findall(text)]
    
    def extract_hashtags(self, text):
        """Extract hashtags from text"""
        if not text:
            return []
        return [hashtag[1:] for hashtag in self.hashtag_pattern.findall(text)]
    
    def extract_urls(self, text):
        """Extract URLs from text"""
        if not text:
            return []
        return self.url_pattern.findall(text)
    
    def has_emoji(self, text):
        """Check if text contains emojis"""
        if not text:
            return False
        return bool(self.emoji_pattern.search(text))
    
    def remove_urls(self, text):
        """Remove URLs from text"""
        if not text:
            return ""
        return self.url_pattern.sub('', text).strip()
    
    def calculate_engagement_metrics(self, comment_data):
        """Calculate basic engagement metrics for a comment"""
        metrics = {
            'has_mentions': len(self.extract_mentions(comment_data.get('text', ''))) > 0,
            'has_hashtags': len(self.extract_hashtags(comment_data.get('text', ''))) > 0,
            'has_urls': len(self.extract_urls(comment_data.get('text', ''))) > 0,
            'has_emoji': self.has_emoji(comment_data.get('text', '')),
            'text_length': len(comment_data.get('text', '')),
            'word_count': len(comment_data.get('text', '').split()),
            'likes_count': comment_data.get('likes', 0),
            'replies_count': comment_data.get('replies', 0),
            'retweets_count': comment_data.get('retweets', 0)
        }
        
        return metrics
    
    def categorize_comment_sentiment(self, text):
        """Basic sentiment categorization (for future ML enhancement)"""
        if not text:
            return "neutral"
            
        # Simple keyword-based sentiment (to be replaced with ML model)
        positive_words = ['love', 'great', 'awesome', 'excellent', 'amazing', 'good', 'best', 'perfect', 'wonderful', 'fantastic']
        negative_words = ['hate', 'terrible', 'awful', 'bad', 'worst', 'horrible', 'disgusting', 'stupid', 'pathetic', 'useless']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"
    
    def extract_comment_id_from_url(self, url):
        """Extract comment ID from Twitter URL"""
        if not url:
            return None
            
        # Pattern for Twitter status URLs
        pattern = r'/status/(\d+)'
        match = re.search(pattern, url)
        return match.group(1) if match else None
    
    def validate_comment_data(self, comment):
        """Validate comment data structure"""
        required_fields = ['text', 'author_username', 'comment_id']
        
        for field in required_fields:
            if field not in comment or not comment[field]:
                logging.warning(f"Missing or empty required field: {field}")
                return False
                
        return True