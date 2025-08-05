#!/usr/bin/env python3
"""
Multi-Source Data Collector for Pump & Dump Detection
Integrates data from multiple social media and financial platforms
"""

import asyncio
import aiohttp
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
import time
import json
import re
from textblob import TextBlob
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataSource(Enum):
    """Available data sources"""
    REDDIT = "reddit"
    TWITTER = "twitter"
    DISCORD = "discord"
    STOCKTWITS = "stocktwits"
    YAHOO_FINANCE = "yahoo_finance"
    ALPHA_VANTAGE = "alpha_vantage"
    FINNHUB = "finnhub"
    IEX_CLOUD = "iex_cloud"
    POLYGON = "polygon"
    QUANDL = "quandl"
    NEWS_API = "news_api"
    TELEGRAM = "telegram"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    FACEBOOK = "facebook"

@dataclass
class DataSourceConfig:
    """Configuration for each data source"""
    source: DataSource
    enabled: bool = True
    api_key: Optional[str] = None
    rate_limit: int = 100  # requests per hour
    priority: int = 1  # 1=highest, 5=lowest
    endpoints: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    
@dataclass
class CollectedData:
    """Standardized data structure for all sources"""
    source: DataSource
    timestamp: datetime
    content: str
    author: str
    platform_id: str
    engagement_score: float
    sentiment_score: float
    ticker_mentions: List[str]
    metadata: Dict[str, Any]
    risk_indicators: Dict[str, Any]

class MultiSourceCollector:
    """Main collector class that orchestrates data collection from multiple sources"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.data_sources = {}
        self.collected_data = []
        self.session = None
        self.rate_limiters = {}
        self.last_collection = {}
        
        # Initialize collectors for each source
        self._initialize_collectors()
        
        # Load configuration
        if config_file:
            self._load_config(config_file)
        else:
            self._setup_default_config()
    
    def _initialize_collectors(self):
        """Initialize individual collectors for each data source"""
        self.collectors = {
            DataSource.REDDIT: RedditCollector(),
            DataSource.TWITTER: TwitterCollector(),
            DataSource.DISCORD: DiscordCollector(),
            DataSource.STOCKTWITS: StockTwitsCollector(),
            DataSource.YAHOO_FINANCE: YahooFinanceCollector(),
            DataSource.ALPHA_VANTAGE: AlphaVantageCollector(),
            DataSource.FINNHUB: FinnhubCollector(),
            DataSource.IEX_CLOUD: IEXCloudCollector(),
            DataSource.NEWS_API: NewsAPICollector(),
            DataSource.TELEGRAM: TelegramCollector(),
            DataSource.YOUTUBE: YouTubeCollector(),
        }
    
    def _setup_default_config(self):
        """Setup default configuration for all data sources"""
        self.data_sources = {
            DataSource.REDDIT: DataSourceConfig(
                source=DataSource.REDDIT,
                enabled=True,
                rate_limit=200,
                priority=1,
                endpoints=["wallstreetbets", "stocks", "investing", "SecurityAnalysis", "pennystocks"],
                keywords=["pump", "moon", "rocket", "squeeze", "YOLO", "diamond hands"]
            ),
            DataSource.TWITTER: DataSourceConfig(
                source=DataSource.TWITTER,
                enabled=True,
                rate_limit=100,
                priority=2,
                keywords=["$", "stock", "pump", "moon", "rocket", "buy", "sell"]
            ),
            DataSource.STOCKTWITS: DataSourceConfig(
                source=DataSource.STOCKTWITS,
                enabled=True,
                rate_limit=50,
                priority=1,
                keywords=["bullish", "bearish", "long", "short"]
            ),
            DataSource.YAHOO_FINANCE: DataSourceConfig(
                source=DataSource.YAHOO_FINANCE,
                enabled=True,
                rate_limit=2000,
                priority=1
            ),
            DataSource.NEWS_API: DataSourceConfig(
                source=DataSource.NEWS_API,
                enabled=True,
                rate_limit=100,
                priority=3,
                keywords=["stock market", "pump and dump", "SEC investigation", "trading halt"]
            )
        }
    
    async def collect_all_sources(self, duration_minutes: int = 60) -> List[CollectedData]:
        """Collect data from all enabled sources asynchronously"""
        start_time = datetime.now()
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        logger.info(f"🚀 Starting multi-source data collection for {duration_minutes} minutes")
        
        # Create async session
        async with aiohttp.ClientSession() as session:
            self.session = session
            
            tasks = []
            for source, config in self.data_sources.items():
                if config.enabled and source in self.collectors:
                    task = asyncio.create_task(
                        self._collect_from_source(source, config, duration_minutes)
                    )
                    tasks.append(task)
            
            # Wait for all tasks to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            total_collected = 0
            for result in results:
                if isinstance(result, list):
                    self.collected_data.extend(result)
                    total_collected += len(result)
                elif isinstance(result, Exception):
                    logger.error(f"Collection error: {result}")
        
        logger.info(f"✅ Multi-source collection complete: {total_collected} items from {len(tasks)} sources")
        return self.collected_data
    
    async def _collect_from_source(self, source: DataSource, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        """Collect data from a specific source"""
        try:
            collector = self.collectors[source]
            
            if hasattr(collector, 'collect_async'):
                data = await collector.collect_async(config, duration)
            else:
                # Fallback to sync collection in thread pool
                loop = asyncio.get_event_loop()
                data = await loop.run_in_executor(
                    None, 
                    collector.collect_sync, 
                    config, 
                    duration
                )
            
            logger.info(f"✅ {source.value}: collected {len(data)} items")
            return data
            
        except Exception as e:
            logger.error(f"❌ {source.value} collection failed: {e}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get collection statistics"""
        if not self.collected_data:
            return {"total": 0, "sources": {}}
        
        stats = {
            "total": len(self.collected_data),
            "sources": {},
            "timeframe": {
                "start": min(item.timestamp for item in self.collected_data),
                "end": max(item.timestamp for item in self.collected_data)
            },
            "sentiment": {
                "positive": len([d for d in self.collected_data if d.sentiment_score > 0.1]),
                "negative": len([d for d in self.collected_data if d.sentiment_score < -0.1]),
                "neutral": len([d for d in self.collected_data if abs(d.sentiment_score) <= 0.1])
            },
            "top_tickers": self._get_top_tickers(),
            "high_risk_count": len([d for d in self.collected_data if d.risk_indicators.get("risk_level", "LOW") == "HIGH"])
        }
        
        # Per-source statistics
        for source in DataSource:
            source_data = [d for d in self.collected_data if d.source == source]
            if source_data:
                stats["sources"][source.value] = {
                    "count": len(source_data),
                    "avg_engagement": np.mean([d.engagement_score for d in source_data]),
                    "avg_sentiment": np.mean([d.sentiment_score for d in source_data])
                }
        
        return stats
    
    def _get_top_tickers(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most mentioned tickers"""
        ticker_counts = {}
        for item in self.collected_data:
            for ticker in item.ticker_mentions:
                ticker_counts[ticker] = ticker_counts.get(ticker, 0) + 1
        
        return [
            {"ticker": ticker, "mentions": count} 
            for ticker, count in sorted(ticker_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
        ]

class BaseCollector:
    """Base class for all data source collectors"""
    
    def __init__(self):
        self.name = self.__class__.__name__
        self.rate_limiter = {}
    
    def extract_tickers(self, text: str) -> List[str]:
        """Extract stock tickers from text"""
        # Pattern for stock tickers ($AAPL, TSLA, etc.)
        patterns = [
            r'\$([A-Z]{1,5})\b',  # $AAPL format
            r'\b([A-Z]{2,5})\b(?=\s|$)',  # AAPL format (2-5 caps)
        ]
        
        tickers = set()
        for pattern in patterns:
            matches = re.findall(pattern, text.upper())
            tickers.update(matches)
        
        # Filter out common false positives
        exclude = {"THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "CAN", "HER", "WAS", "ONE", "OUR", "HAD", "DAY", "GET", "USE", "MAN", "NEW", "NOW", "WAY", "MAY", "SAY", "SEE", "HIM", "TWO", "HOW", "ITS", "WHO", "DID", "YES", "HIS", "HAS", "HAD", "LOL", "OMG", "WTF", "TBH", "IMO", "SEC", "NYSE", "NASDAQ", "ETF", "IPO", "CEO", "CFO", "USD", "API"}
        
        return list(tickers - exclude)
    
    def calculate_sentiment(self, text: str) -> float:
        """Calculate sentiment score using TextBlob"""
        try:
            blob = TextBlob(text)
            return blob.sentiment.polarity
        except:
            return 0.0
    
    def calculate_risk_indicators(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate risk indicators based on content"""
        text = data.get("content", "").lower()
        
        # Pump keywords with weights
        pump_keywords = {
            "pump": 3, "moon": 2, "rocket": 2, "squeeze": 3,
            "yolo": 2, "diamond hands": 1, "to the moon": 3,
            "buy now": 2, "don't miss": 2, "last chance": 3,
            "insider": 4, "guaranteed": 4, "sure thing": 3
        }
        
        risk_score = 0
        found_keywords = []
        
        for keyword, weight in pump_keywords.items():
            if keyword in text:
                risk_score += weight
                found_keywords.append(keyword)
        
        # Additional risk factors
        engagement = data.get("engagement_score", 0)
        if engagement > 1000:  # High engagement
            risk_score += 2
        
        sentiment = data.get("sentiment_score", 0)
        if sentiment > 0.5:  # Very positive sentiment
            risk_score += 1
        
        # Determine risk level
        if risk_score >= 8:
            risk_level = "CRITICAL"
        elif risk_score >= 5:
            risk_level = "HIGH"
        elif risk_score >= 2:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "pump_keywords": found_keywords,
            "total_keywords": len(found_keywords)
        }

class RedditCollector(BaseCollector):
    """Enhanced Reddit data collector"""
    
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        """Collect Reddit data synchronously"""
        try:
            # Import Reddit collector from existing modules
            from reddit_data_collector import RedditDataCollector
            
            collector = RedditDataCollector()
            collected_data = []
            
            for subreddit in config.endpoints:
                try:
                    posts = collector.collect_posts_from_subreddit(subreddit, limit=50)
                    
                    for post in posts:
                        data = CollectedData(
                            source=DataSource.REDDIT,
                            timestamp=datetime.now(),
                            content=f"{post.get('title', '')} {post.get('selftext', '')}",
                            author=post.get('author', 'unknown'),
                            platform_id=post.get('id', ''),
                            engagement_score=post.get('score', 0) + post.get('num_comments', 0),
                            sentiment_score=self.calculate_sentiment(post.get('title', '')),
                            ticker_mentions=self.extract_tickers(post.get('title', '')),
                            metadata={
                                "subreddit": subreddit,
                                "url": post.get('url', ''),
                                "created_utc": post.get('created_utc', 0)
                            },
                            risk_indicators=self.calculate_risk_indicators({
                                "content": post.get('title', ''),
                                "engagement_score": post.get('score', 0),
                                "sentiment_score": self.calculate_sentiment(post.get('title', ''))
                            })
                        )
                        collected_data.append(data)
                        
                except Exception as e:
                    logger.error(f"Error collecting from r/{subreddit}: {e}")
            
            return collected_data
            
        except Exception as e:
            logger.error(f"Reddit collection error: {e}")
            return []

class TwitterCollector(BaseCollector):
    """Twitter/X data collector"""
    
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        """Collect Twitter data (placeholder - requires Twitter API v2)"""
        # Note: Twitter API requires special access and complex authentication
        # This is a placeholder structure for when you get Twitter API access
        
        logger.info("Twitter collector initialized (requires API keys)")
        return []

class StockTwitsCollector(BaseCollector):
    """StockTwits data collector"""
    
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        """Collect StockTwits data"""
        try:
            collected_data = []
            
            # StockTwits public API endpoints
            base_url = "https://api.stocktwits.com/api/2/streams"
            
            # Collect trending stocks
            response = requests.get(f"{base_url}/trending.json")
            if response.status_code == 200:
                data = response.json()
                
                for message in data.get('messages', []):
                    content = message.get('body', '')
                    
                    data_item = CollectedData(
                        source=DataSource.STOCKTWITS,
                        timestamp=datetime.now(),
                        content=content,
                        author=message.get('user', {}).get('username', 'unknown'),
                        platform_id=str(message.get('id', '')),
                        engagement_score=message.get('likes', {}).get('total', 0),
                        sentiment_score=self.calculate_sentiment(content),
                        ticker_mentions=self.extract_tickers(content),
                        metadata={
                            "created_at": message.get('created_at', ''),
                            "source": message.get('source', {}).get('title', '')
                        },
                        risk_indicators=self.calculate_risk_indicators({
                            "content": content,
                            "engagement_score": message.get('likes', {}).get('total', 0),
                            "sentiment_score": self.calculate_sentiment(content)
                        })
                    )
                    collected_data.append(data_item)
            
            return collected_data
            
        except Exception as e:
            logger.error(f"StockTwits collection error: {e}")
            return []

class YahooFinanceCollector(BaseCollector):
    """Yahoo Finance data collector for market data"""
    
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        """Collect Yahoo Finance data"""
        try:
            collected_data = []
            
            # Get trending tickers
            trending_tickers = ["AAPL", "TSLA", "NVDA", "AMD", "MSFT", "GOOGL", "AMZN", "META", "NFLX", "PYPL"]
            
            for ticker in trending_tickers:
                try:
                    stock = yf.Ticker(ticker)
                    info = stock.info
                    hist = stock.history(period="1d")
                    
                    if not hist.empty:
                        current_price = hist['Close'].iloc[-1]
                        volume = hist['Volume'].iloc[-1]
                        
                        # Create synthetic content for analysis
                        content = f"Stock {ticker} trading at ${current_price:.2f} with volume {volume:,}"
                        
                        data_item = CollectedData(
                            source=DataSource.YAHOO_FINANCE,
                            timestamp=datetime.now(),
                            content=content,
                            author="yahoo_finance",
                            platform_id=ticker,
                            engagement_score=float(volume) / 1000000,  # Volume in millions
                            sentiment_score=0.0,  # Neutral for market data
                            ticker_mentions=[ticker],
                            metadata={
                                "price": current_price,
                                "volume": volume,
                                "market_cap": info.get("marketCap", 0),
                                "pe_ratio": info.get("trailingPE", 0)
                            },
                            risk_indicators={
                                "risk_score": 0,
                                "risk_level": "LOW",
                                "pump_keywords": [],
                                "total_keywords": 0
                            }
                        )
                        collected_data.append(data_item)
                        
                except Exception as e:
                    logger.error(f"Error collecting {ticker}: {e}")
                    
            return collected_data
            
        except Exception as e:
            logger.error(f"Yahoo Finance collection error: {e}")
            return []

class NewsAPICollector(BaseCollector):
    """News API collector for financial news"""
    
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        """Collect financial news (requires News API key)"""
        try:
            if not config.api_key:
                logger.warning("News API key not provided")
                return []
            
            collected_data = []
            
            # Search for financial news
            keywords = ["stock market", "pump and dump", "SEC", "trading halt", "penny stocks"]
            
            for keyword in keywords:
                try:
                    url = "https://newsapi.org/v2/everything"
                    params = {
                        "q": keyword,
                        "language": "en",
                        "sortBy": "publishedAt",
                        "apiKey": config.api_key,
                        "pageSize": 20
                    }
                    
                    response = requests.get(url, params=params)
                    if response.status_code == 200:
                        data = response.json()
                        
                        for article in data.get('articles', []):
                            content = f"{article.get('title', '')} {article.get('description', '')}"
                            
                            data_item = CollectedData(
                                source=DataSource.NEWS_API,
                                timestamp=datetime.now(),
                                content=content,
                                author=article.get('source', {}).get('name', 'unknown'),
                                platform_id=article.get('url', ''),
                                engagement_score=0,  # News doesn't have engagement scores
                                sentiment_score=self.calculate_sentiment(content),
                                ticker_mentions=self.extract_tickers(content),
                                metadata={
                                    "published_at": article.get('publishedAt', ''),
                                    "url": article.get('url', ''),
                                    "source": article.get('source', {}).get('name', '')
                                },
                                risk_indicators=self.calculate_risk_indicators({
                                    "content": content,
                                    "engagement_score": 0,
                                    "sentiment_score": self.calculate_sentiment(content)
                                })
                            )
                            collected_data.append(data_item)
                
                except Exception as e:
                    logger.error(f"Error collecting news for '{keyword}': {e}")
            
            return collected_data
            
        except Exception as e:
            logger.error(f"News API collection error: {e}")
            return []

# Placeholder collectors for other sources
class DiscordCollector(BaseCollector):
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        logger.info("Discord collector placeholder (requires bot setup)")
        return []

class TelegramCollector(BaseCollector):
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        logger.info("Telegram collector placeholder (requires bot API)")
        return []

class YouTubeCollector(BaseCollector):
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        logger.info("YouTube collector placeholder (requires YouTube API)")
        return []

class AlphaVantageCollector(BaseCollector):
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        logger.info("Alpha Vantage collector placeholder (requires API key)")
        return []

class FinnhubCollector(BaseCollector):
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        logger.info("Finnhub collector placeholder (requires API key)")
        return []

class IEXCloudCollector(BaseCollector):
    def collect_sync(self, config: DataSourceConfig, duration: int) -> List[CollectedData]:
        logger.info("IEX Cloud collector placeholder (requires API key)")
        return []

# Factory function
def create_multi_source_collector(config_file: Optional[str] = None) -> MultiSourceCollector:
    """Create and configure multi-source collector"""
    return MultiSourceCollector(config_file)

# Example usage and testing
if __name__ == "__main__":
    async def test_collector():
        collector = create_multi_source_collector()
        
        print("🚀 Testing Multi-Source Data Collector")
        print(f"📊 Configured sources: {len(collector.data_sources)}")
        
        # Test collection for 1 minute
        data = await collector.collect_all_sources(duration_minutes=1)
        
        print(f"✅ Collected {len(data)} items")
        
        # Show statistics
        stats = collector.get_statistics()
        print("\n📈 Collection Statistics:")
        print(f"Total items: {stats['total']}")
        print(f"Sources active: {len(stats['sources'])}")
        print(f"High risk items: {stats['high_risk_count']}")
        
        if stats['top_tickers']:
            print("\n🎯 Top Tickers:")
            for ticker_info in stats['top_tickers'][:5]:
                print(f"  {ticker_info['ticker']}: {ticker_info['mentions']} mentions")
    
    # Run test
    asyncio.run(test_collector())