# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a Python-based Reddit Pump & Dump Detection System that monitors social media for suspicious stock manipulation patterns. The system uses a Streamlit web dashboard to visualize real-time monitoring of Reddit posts for pump and dump schemes.

## Architecture

The codebase consists of:

1. **Main Dashboard** (`src/pump_dump_dashboard.py`) - The primary Streamlit application with complete functionality
2. **Configuration System** (`src/config.py`) - Centralized configuration management with environment overrides
3. **Data Models** (`src/data_models.py`) - Comprehensive dataclasses for structured data handling
4. **Database** - SQLite database for storing Reddit posts and pattern analysis
5. **Data Storage** - Local `data/` directory for logs and exports

## Key Components

### Core Detection Engine
- **EnhancedRedditPumpDumpDetector** - Main detection class that handles Reddit API integration, data collection, and analysis
- **Pump Score Calculation** - Multi-factor scoring system based on keywords, engagement, and sentiment
- **Sentiment Analysis** - TextBlob-based sentiment scoring
- **Risk Assessment** - Categorizes posts into LOW/MEDIUM/HIGH/CRITICAL risk levels

### Data Flow
1. Reddit posts collected from multiple subreddits (`wallstreetbets`, `stocks`, `investing`, etc.)
2. Posts analyzed for stock tickers, pump keywords, and sentiment
3. Data stored in SQLite database with risk categorization
4. Streamlit dashboard displays real-time analysis and alerts

### Enhanced Database Schema
- **posts** - Main table for storing analyzed Reddit posts with full metadata
- **comments** - Table for storing Reddit comments with analysis
- **users** - Table for storing Reddit user information
- **subreddits** - Table for storing subreddit metadata
- **suspicious_patterns** - Enhanced table for detected coordination patterns
- **stock_tickers** - Cache table for validated stock ticker information
- **system_metadata** - System configuration and metadata
- Uses SQLite with WAL mode, connection pooling, and performance optimization

## Common Development Commands

### Running the Application
```bash
# Install dependencies
pip install -r requirements.txt

# Run the Streamlit dashboard
streamlit run src/pump_dump_dashboard.py
```

### Environment Setup
Create a `.env` file in the project root with:
```
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=PumpDumpDetector/2.0
```

### Enhanced Database Operations
The application uses an enhanced database layer with connection pooling and comprehensive CRUD operations:
- **Automatic Migration**: Existing data is automatically migrated to the new schema
- **Backup/Recovery**: Use "💾 Create Backup" button for database backups
- **Maintenance**: Use "🔧 Vacuum Database" for optimization
- **Data Cleanup**: Use "🧹 Cleanup Old Data" to remove data older than 30 days
- **Demo Data**: Use "📊 Load Demo Data" button for testing
- **Data Export**: Use export buttons for JSON/CSV downloads
- **Performance Monitoring**: Real-time database statistics in sidebar

### Testing and Debugging
- Use "🔍 Test Reddit Connection" to verify API connectivity
- Use "💾 Test Database" to check database schema and contents
- Monitor logs in `data/pump_dump.log`
- Demo data generation available for testing without live Reddit data

## Key Features

1. **Real-time Monitoring** - Continuous collection from Reddit API
2. **Advanced Risk Scoring** - Multi-factor pump score calculation
3. **Sentiment Analysis** - TextBlob integration for emotion detection
4. **Pattern Detection** - Identifies coordinated manipulation attempts
5. **Technical Analysis** - Stock price and volume analysis integration
6. **Data Export** - JSON/CSV export capabilities
7. **Visual Dashboard** - Interactive charts and risk alerts

## Configuration

The system uses a centralized configuration system (`src/config.py`) that supports:
- Environment variable overrides
- Performance tuning parameters
- Risk thresholds
- Reddit API settings
- Database configuration

## Security Considerations

This is a defensive security tool for detecting financial manipulation. The system:
- Monitors public social media for suspicious patterns
- Helps identify potential pump and dump schemes
- Provides risk assessment and alerts
- Does not perform any market manipulation itself

## Common Issues

1. **Reddit API Rate Limits** - System includes rate limiting and retry logic
2. **Database Schema Changes** - Use schema fix button to update database structure
3. **Missing Data** - Load demo data for testing when no live data is available
4. **404 Errors** - Ensure all dependencies are installed and Reddit credentials are configured

## Development Notes

- The system uses dataclasses for type safety and structured data
- Comprehensive logging is implemented for debugging
- The dashboard includes both live and demo data modes
- Error handling is implemented throughout the collection pipeline
- Cache system reduces API calls and improves performance