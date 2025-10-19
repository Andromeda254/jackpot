import tweepy
from textblob import TextBlob

class SentimentAnalyzer:
    def __init__(self, twitter_api):
        self.api = twitter_api
    
    def get_team_sentiment(self, team_name, hours_before_match=24):
        """
        Analyze fan sentiment before matches
        """
        # Search tweets
        tweets = self.api.search_tweets(
            q=f"{team_name} -filter:retweets",
            lang="en",
            count=100,
            result_type="recent"
        )
        
        sentiments = []
        for tweet in tweets:
            analysis = TextBlob(tweet.text)
            sentiments.append(analysis.sentiment.polarity)
        
        avg_sentiment = np.mean(sentiments)
        sentiment_volatility = np.std(sentiments)
        
        return {
            'sentiment_score': avg_sentiment,
            'sentiment_volatility': sentiment_volatility,
            'tweet_volume': len(tweets)
        }