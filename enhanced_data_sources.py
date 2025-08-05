#!/usr/bin/env python3
"""
Enhanced Data Sources for Pump & Dump Detection
Extends existing data collection with additional sources using only standard libraries
"""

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
import sqlite3
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class EnhancedDataPoint:
    """Enhanced data point from any source"""
    source: str
    timestamp: datetime
    content: str
    author: str
    platform_id: str
    engagement_score: float
    sentiment_score: float
    ticker_mentions: List[str]
    risk_level: str
    risk_score: int
    metadata: Dict[str, Any] = field(default_factory=dict)

class EnhancedDataCollector:
    """Enhanced data collector that works with existing infrastructure"""
    
    def __init__(self, db_path: str = "data/financial_data.db"):
        self.db_path = db_path
        self.sources_enabled = {
            "yahoo_finance": True,
            "stocktwits": True,
            "news_api": False,  # Requires API key
            "sec_filings": True,
            "market_data": True
        }
        self.collected_data = []
        
    def extract_tickers(self, text: str) -> List[str]:
        """Enhanced ticker extraction"""
        patterns = [
            r'\$([A-Z]{1,5})\b',  # $AAPL format
            r'\b([A-Z]{2,5})\b(?=\s|$|[^A-Z])',  # AAPL format
        ]
        
        tickers = set()
        for pattern in patterns:
            matches = re.findall(pattern, text.upper())
            tickers.update(matches)
        
        # Enhanced exclusion list
        exclude = {
            "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "CAN", "HER", 
            "WAS", "ONE", "OUR", "HAD", "DAY", "GET", "USE", "MAN", "NEW", "NOW", 
            "WAY", "MAY", "SAY", "SEE", "HIM", "TWO", "HOW", "ITS", "WHO", "DID", 
            "YES", "HIS", "HAS", "HAD", "LOL", "OMG", "WTF", "TBH", "IMO", "SEC", 
            "NYSE", "NASDAQ", "ETF", "IPO", "CEO", "CFO", "USD", "API", "ITS", 
            "HER", "HIS", "HIM", "SHE", "HE", "WE", "THEY", "THEM", "THIS", "THAT",
            "WITH", "FROM", "HAVE", "BEEN", "WERE", "SAID", "EACH", "WHICH", "WILL",
            "THERE", "THEIR", "WOULD", "COULD", "SHOULD", "ABOUT", "AFTER", "BEFORE"
        }
        
        return list(tickers - exclude)
    
    def calculate_sentiment(self, text: str) -> float:
        """Calculate sentiment with error handling"""
        try:
            blob = TextBlob(text)
            return blob.sentiment.polarity
        except:
            return 0.0
    
    def calculate_risk_score(self, text: str, engagement: float = 0) -> Dict[str, Any]:
        """Enhanced risk scoring"""
        text_lower = text.lower()
        
        # Enhanced pump keywords with weights
        pump_keywords = {
            "pump": 4, "moon": 3, "rocket": 3, "squeeze": 4, "mooning": 4,
            "yolo": 2, "diamond hands": 2, "to the moon": 4, "hold": 1,
            "buy now": 3, "don't miss": 3, "last chance": 4, "limited time": 3,
            "insider": 5, "guaranteed": 5, "sure thing": 4, "can't lose": 5,
            "going parabolic": 4, "breakout": 2, "explosive": 3,
            "next tesla": 3, "next amazon": 3, "hidden gem": 3,
            "undervalued": 2, "massive potential": 3, "10x": 4, "100x": 5
        }
        
        risk_score = 0
        found_keywords = []
        
        for keyword, weight in pump_keywords.items():
            if keyword in text_lower:
                risk_score += weight
                found_keywords.append(keyword)
        
        # Engagement boost
        if engagement > 1000:
            risk_score += 2
        elif engagement > 500:
            risk_score += 1
        
        # Excessive punctuation
        if text.count('!') > 3 or text.count('🚀') > 0 or text.count('💎') > 0:
            risk_score += 1
        
        # All caps detection
        caps_words = sum(1 for word in text.split() if word.isupper() and len(word) > 2)
        if caps_words > 3:
            risk_score += 2
        
        # Determine risk level
        if risk_score >= 10:
            risk_level = "CRITICAL"
        elif risk_score >= 6:
            risk_level = "HIGH"
        elif risk_score >= 3:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "pump_keywords": found_keywords
        }
    
    def collect_yahoo_finance_data(self, tickers: List[str] = None) -> List[EnhancedDataPoint]:
        """Collect enhanced Yahoo Finance data"""
        if not tickers:
            # Popular meme/pump stocks
            tickers = ["GME", "AMC", "BBBY", "SPCE", "PLTR", "BB", "NOK", "CLOV", "WISH", "SNDL"]
        
        data_points = []
        
        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                hist = stock.history(period="5d")
                
                if hist.empty:
                    continue
                
                # Calculate price movement
                current_price = hist['Close'].iloc[-1]
                prev_price = hist['Close'].iloc[0] if len(hist) > 1 else current_price
                price_change = ((current_price - prev_price) / prev_price) * 100
                
                volume = int(hist['Volume'].iloc[-1])
                avg_volume = int(hist['Volume'].mean())
                volume_ratio = volume / avg_volume if avg_volume > 0 else 1
                
                # Create content
                content = f"${ticker} at ${current_price:.2f} ({price_change:+.1f}%) Volume: {volume:,} ({volume_ratio:.1f}x avg)"
                
                # Risk based on unusual activity
                risk_score = 0
                if abs(price_change) > 10:
                    risk_score += 3
                if volume_ratio > 2:
                    risk_score += 2
                if abs(price_change) > 20:
                    risk_score += 3
                
                risk_level = "HIGH" if risk_score >= 5 else "MEDIUM" if risk_score >= 3 else "LOW"
                
                data_point = EnhancedDataPoint(
                    source="yahoo_finance",
                    timestamp=datetime.now(),
                    content=content,
                    author="yahoo_finance",
                    platform_id=ticker,
                    engagement_score=volume / 1000000,  # Volume in millions
                    sentiment_score=0.1 if price_change > 0 else -0.1 if price_change < 0 else 0,
                    ticker_mentions=[ticker],
                    risk_level=risk_level,
                    risk_score=risk_score,
                    metadata={
                        "price": current_price,
                        "price_change": price_change,
                        "volume": volume,
                        "volume_ratio": volume_ratio,
                        "market_cap": info.get("marketCap", 0)
                    }
                )
                
                data_points.append(data_point)
                
            except Exception as e:
                logger.error(f"Error collecting {ticker}: {e}")
        
        return data_points
    
    def collect_stocktwits_data(self) -> List[EnhancedDataPoint]:
        """Collect StockTwits trending data"""
        data_points = []
        
        try:
            # Get trending stocks from StockTwits
            url = "https://api.stocktwits.com/api/2/streams/trending.json"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                for message in data.get('messages', []):
                    content = message.get('body', '')
                    if not content:
                        continue
                    
                    tickers = self.extract_tickers(content)
                    sentiment = self.calculate_sentiment(content)
                    risk_data = self.calculate_risk_score(content, message.get('likes', {}).get('total', 0))
                    
                    data_point = EnhancedDataPoint(
                        source="stocktwits",
                        timestamp=datetime.now(),
                        content=content,
                        author=message.get('user', {}).get('username', 'unknown'),
                        platform_id=str(message.get('id', '')),
                        engagement_score=message.get('likes', {}).get('total', 0),
                        sentiment_score=sentiment,
                        ticker_mentions=tickers,
                        risk_level=risk_data['risk_level'],
                        risk_score=risk_data['risk_score'],
                        metadata={
                            "created_at": message.get('created_at', ''),
                            "source_title": message.get('source', {}).get('title', ''),
                            "pump_keywords": risk_data['pump_keywords']
                        }
                    )
                    
                    data_points.append(data_point)
                    
        except Exception as e:
            logger.error(f"StockTwits collection error: {e}")
        
        return data_points
    
    def collect_sec_unusual_activity(self) -> List[EnhancedDataPoint]:
        """Monitor for SEC filing unusual activity (simplified)"""
        data_points = []
        
        # This would integrate with SEC EDGAR API in a real implementation
        # For now, create sample data for demonstration
        try:
            sample_filings = [
                {
                    "ticker": "EXAMPLE",
                    "form_type": "8-K",  # Current report
                    "description": "Material Agreement Filing",
                    "filing_date": datetime.now() - timedelta(hours=2)
                }
            ]
            
            for filing in sample_filings:
                content = f"{filing['ticker']} filed {filing['form_type']}: {filing['description']}"
                
                data_point = EnhancedDataPoint(
                    source="sec_filings",
                    timestamp=filing['filing_date'],
                    content=content,
                    author="sec_edgar",
                    platform_id=f"{filing['ticker']}_{filing['form_type']}",
                    engagement_score=0,
                    sentiment_score=0,
                    ticker_mentions=[filing['ticker']],
                    risk_level="MEDIUM",  # SEC filings are noteworthy
                    risk_score=2,
                    metadata={
                        "form_type": filing['form_type'],
                        "filing_date": filing['filing_date'].isoformat()
                    }
                )
                
                data_points.append(data_point)
                
        except Exception as e:
            logger.error(f"SEC filing collection error: {e}")
        
        return data_points
    
    def collect_all_sources(self, duration_minutes: int = 5) -> List[EnhancedDataPoint]:
        """Collect from all enabled sources"""
        logger.info(f"🚀 Starting enhanced data collection for {duration_minutes} minutes")
        
        all_data = []
        
        # Yahoo Finance data
        if self.sources_enabled.get("yahoo_finance", True):
            try:
                yahoo_data = self.collect_yahoo_finance_data()
                all_data.extend(yahoo_data)
                logger.info(f"✅ Yahoo Finance: {len(yahoo_data)} items")
            except Exception as e:
                logger.error(f"❌ Yahoo Finance failed: {e}")
        
        # StockTwits data
        if self.sources_enabled.get("stocktwits", True):
            try:
                stocktwits_data = self.collect_stocktwits_data()
                all_data.extend(stocktwits_data)
                logger.info(f"✅ StockTwits: {len(stocktwits_data)} items")
            except Exception as e:
                logger.error(f"❌ StockTwits failed: {e}")
        
        # SEC filings
        if self.sources_enabled.get("sec_filings", True):
            try:
                sec_data = self.collect_sec_unusual_activity()
                all_data.extend(sec_data)
                logger.info(f"✅ SEC Filings: {len(sec_data)} items")
            except Exception as e:
                logger.error(f"❌ SEC filings failed: {e}")
        
        self.collected_data = all_data
        logger.info(f"✅ Total collected: {len(all_data)} items from enhanced sources")
        
        return all_data
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        if not self.collected_data:
            return {"total": 0, "message": "No data collected"}
        
        total = len(self.collected_data)
        
        # Risk distribution
        risk_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
        for item in self.collected_data:
            risk_counts[item.risk_level] += 1
        
        # Source distribution
        source_counts = {}
        for item in self.collected_data:
            source_counts[item.source] = source_counts.get(item.source, 0) + 1
        
        # Ticker mentions
        ticker_counts = {}
        for item in self.collected_data:
            for ticker in item.ticker_mentions:
                ticker_counts[ticker] = ticker_counts.get(ticker, 0) + 1
        
        top_tickers = sorted(ticker_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Sentiment analysis
        sentiments = [item.sentiment_score for item in self.collected_data]
        avg_sentiment = np.mean(sentiments) if sentiments else 0
        
        positive = sum(1 for s in sentiments if s > 0.1)
        negative = sum(1 for s in sentiments if s < -0.1)
        neutral = total - positive - negative
        
        return {
            "total": total,
            "risk_distribution": risk_counts,
            "source_distribution": source_counts,
            "top_tickers": [{"ticker": t[0], "mentions": t[1]} for t in top_tickers],
            "sentiment": {
                "average": avg_sentiment,
                "positive": positive,
                "negative": negative,
                "neutral": neutral
            },
            "high_risk_count": risk_counts.get("HIGH", 0) + risk_counts.get("CRITICAL", 0),
            "collection_time": datetime.now().isoformat()
        }
    
    def save_to_database(self):
        """Save collected data to database"""
        if not self.collected_data:
            return
        
        try:
            # Ensure data directory exists
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create enhanced_data table if it doesn't exist
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS enhanced_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT,
                    timestamp TEXT,
                    content TEXT,
                    author TEXT,
                    platform_id TEXT,
                    engagement_score REAL,
                    sentiment_score REAL,
                    ticker_mentions TEXT,
                    risk_level TEXT,
                    risk_score INTEGER,
                    metadata TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Insert data
            for item in self.collected_data:
                cursor.execute('''
                    INSERT INTO enhanced_data 
                    (source, timestamp, content, author, platform_id, engagement_score,
                     sentiment_score, ticker_mentions, risk_level, risk_score, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    item.source,
                    item.timestamp.isoformat(),
                    item.content,
                    item.author,
                    item.platform_id,
                    item.engagement_score,
                    item.sentiment_score,
                    json.dumps(item.ticker_mentions),
                    item.risk_level,
                    item.risk_score,
                    json.dumps(item.metadata)
                ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Saved {len(self.collected_data)} items to database")
            
        except Exception as e:
            logger.error(f"❌ Database save error: {e}")

# Factory function
def create_enhanced_collector(db_path: str = "data/financial_data.db") -> EnhancedDataCollector:
    """Create enhanced data collector"""
    return EnhancedDataCollector(db_path)

# Test function
def test_enhanced_collector():
    """Test the enhanced collector"""
    print("🧪 Testing Enhanced Data Collector")
    print("=" * 50)
    
    collector = create_enhanced_collector()
    
    print(f"✅ Collector created")
    print(f"📊 Enabled sources: {list(collector.sources_enabled.keys())}")
    
    # Test collection
    print("\n🚀 Testing data collection...")
    data = collector.collect_all_sources(1)
    
    print(f"✅ Collected {len(data)} items")
    
    if data:
        # Show sample
        sample = data[0]
        print(f"\n📄 Sample data:")
        print(f"  Source: {sample.source}")
        print(f"  Content: {sample.content[:60]}...")
        print(f"  Tickers: {sample.ticker_mentions}")
        print(f"  Risk: {sample.risk_level} (score: {sample.risk_score})")
        
        # Show statistics
        stats = collector.get_statistics()
        print(f"\n📈 Statistics:")
        print(f"  Total: {stats['total']}")
        print(f"  High risk: {stats['high_risk_count']}")
        print(f"  Sources: {list(stats['source_distribution'].keys())}")
        
        if stats['top_tickers']:
            print(f"  Top tickers: {[t['ticker'] for t in stats['top_tickers'][:3]]}")
    
    return len(data) > 0

if __name__ == "__main__":
    test_enhanced_collector()