#!/usr/bin/env python3
"""
Dashboard Multi-Source Integration
Integrates the multi-source data collector with the main dashboard
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import asyncio
import logging
from typing import Dict, List, Any, Optional
import json

try:
    from .multi_source_data_collector import (
        MultiSourceCollector, DataSource, CollectedData, 
        create_multi_source_collector
    )
except ImportError:
    from multi_source_data_collector import (
        MultiSourceCollector, DataSource, CollectedData, 
        create_multi_source_collector
    )

logger = logging.getLogger(__name__)

class DashboardMultiSourceManager:
    """Manages multi-source data collection for the dashboard"""
    
    def __init__(self):
        self.collector = None
        self.last_collection_time = None
        self.cached_data = []
        self.cached_stats = {}
        
    def initialize_collector(self) -> bool:
        """Initialize the multi-source collector"""
        try:
            self.collector = create_multi_source_collector()
            logger.info("✅ Multi-source collector initialized")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to initialize multi-source collector: {e}")
            return False
    
    def get_available_sources(self) -> Dict[str, bool]:
        """Get list of available data sources and their status"""
        if not self.collector:
            return {}
        
        return {
            source.value: config.enabled 
            for source, config in self.collector.data_sources.items()
        }
    
    async def collect_data_async(self, duration_minutes: int = 5) -> List[CollectedData]:
        """Collect data from all sources asynchronously"""
        if not self.collector:
            if not self.initialize_collector():
                return []
        
        try:
            data = await self.collector.collect_all_sources(duration_minutes)
            self.cached_data = data
            self.last_collection_time = datetime.now()
            return data
        except Exception as e:
            logger.error(f"Error in async data collection: {e}")
            return []
    
    def collect_data_sync(self, duration_minutes: int = 5) -> List[CollectedData]:
        """Collect data synchronously (for Streamlit compatibility)"""
        try:
            # Run async collection in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            data = loop.run_until_complete(self.collect_data_async(duration_minutes))
            loop.close()
            return data
        except Exception as e:
            logger.error(f"Error in sync data collection: {e}")
            return []
    
    def get_collection_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics from collected data"""
        if not self.collector or not self.cached_data:
            return {"total": 0, "sources": {}, "message": "No data collected yet"}
        
        try:
            stats = self.collector.get_statistics()
            self.cached_stats = stats
            return stats
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {"error": str(e)}

# Global instance
_dashboard_manager = None

def get_dashboard_multi_source_manager() -> DashboardMultiSourceManager:
    """Get or create the dashboard multi-source manager"""
    global _dashboard_manager
    if _dashboard_manager is None:
        _dashboard_manager = DashboardMultiSourceManager()
    return _dashboard_manager

def render_multi_source_overview():
    """Render multi-source data overview section"""
    st.header("🌐 Multi-Source Data Collection")
    
    manager = get_dashboard_multi_source_manager()
    
    # Source availability status
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Data Sources")
        sources = manager.get_available_sources()
        
        if sources:
            for source_name, enabled in sources.items():
                status = "🟢 Active" if enabled else "🔴 Disabled"
                st.write(f"**{source_name.title()}**: {status}")
        else:
            st.info("Initialize collector to see available sources")
    
    with col2:
        st.subheader("⚡ Collection Control")
        
        if st.button("🚀 Initialize Multi-Source Collector"):
            with st.spinner("Initializing collector..."):
                success = manager.initialize_collector()
                if success:
                    st.success("✅ Multi-source collector initialized!")
                    st.rerun()
                else:
                    st.error("❌ Failed to initialize collector")
        
        if manager.collector:
            collection_duration = st.slider("Collection Duration (minutes)", 1, 10, 3)
            
            if st.button("📡 Start Data Collection"):
                with st.spinner(f"Collecting data for {collection_duration} minutes..."):
                    data = manager.collect_data_sync(collection_duration)
                    
                    if data:
                        st.success(f"✅ Collected {len(data)} items from multiple sources!")
                        st.rerun()
                    else:
                        st.warning("⚠️ No data collected. Check source configurations.")

def render_multi_source_statistics():
    """Render multi-source statistics section"""
    manager = get_dashboard_multi_source_manager()
    
    if not manager.collector or not manager.cached_data:
        st.info("📊 No multi-source data available. Run collection first.")
        return
    
    stats = manager.get_collection_statistics()
    
    if "error" in stats:
        st.error(f"Error loading statistics: {stats['error']}")
        return
    
    st.subheader("📈 Collection Statistics")
    
    # Overview metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Items", stats.get("total", 0))
    
    with col2:
        st.metric("Active Sources", len(stats.get("sources", {})))
    
    with col3:
        st.metric("High Risk Items", stats.get("high_risk_count", 0))
    
    with col4:
        sentiment_stats = stats.get("sentiment", {})
        positive = sentiment_stats.get("positive", 0)
        total = stats.get("total", 1)
        positive_pct = (positive / total * 100) if total > 0 else 0
        st.metric("Positive Sentiment", f"{positive_pct:.1f}%")
    
    # Source breakdown chart
    if stats.get("sources"):
        st.subheader("📊 Data by Source")
        
        source_data = []
        for source_name, source_stats in stats["sources"].items():
            source_data.append({
                "Source": source_name.title(),
                "Count": source_stats["count"],
                "Avg Engagement": source_stats["avg_engagement"],
                "Avg Sentiment": source_stats["avg_sentiment"]
            })
        
        source_df = pd.DataFrame(source_data)
        
        # Bar chart of counts by source
        fig_counts = px.bar(
            source_df, 
            x="Source", 
            y="Count",
            title="Data Items by Source",
            color="Count",
            color_continuous_scale="viridis"
        )
        st.plotly_chart(fig_counts, use_container_width=True)
        
        # Scatter plot of engagement vs sentiment
        fig_scatter = px.scatter(
            source_df,
            x="Avg Sentiment",
            y="Avg Engagement",
            size="Count",
            color="Source",
            title="Engagement vs Sentiment by Source"
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    
    # Top tickers
    if stats.get("top_tickers"):
        st.subheader("🎯 Most Mentioned Tickers")
        
        ticker_data = stats["top_tickers"][:10]  # Top 10
        ticker_df = pd.DataFrame(ticker_data)
        
        fig_tickers = px.bar(
            ticker_df,
            x="ticker",
            y="mentions",
            title="Top 10 Most Mentioned Tickers",
            color="mentions",
            color_continuous_scale="reds"
        )
        st.plotly_chart(fig_tickers, use_container_width=True)
    
    # Sentiment distribution
    sentiment_stats = stats.get("sentiment", {})
    if sentiment_stats:
        st.subheader("😊 Sentiment Distribution")
        
        sentiment_data = [
            {"Sentiment": "Positive", "Count": sentiment_stats.get("positive", 0)},
            {"Sentiment": "Neutral", "Count": sentiment_stats.get("neutral", 0)},
            {"Sentiment": "Negative", "Count": sentiment_stats.get("negative", 0)}
        ]
        
        sentiment_df = pd.DataFrame(sentiment_data)
        
        fig_sentiment = px.pie(
            sentiment_df,
            values="Count",
            names="Sentiment",
            title="Sentiment Distribution",
            color_discrete_map={
                "Positive": "#00CC96",
                "Neutral": "#FFA500", 
                "Negative": "#FF6B6B"
            }
        )
        st.plotly_chart(fig_sentiment, use_container_width=True)

def render_multi_source_data_table():
    """Render table of collected multi-source data"""
    manager = get_dashboard_multi_source_manager()
    
    if not manager.cached_data:
        st.info("📋 No data to display. Run collection first.")
        return
    
    st.subheader("📋 Collected Data")
    
    # Convert data to DataFrame
    table_data = []
    for item in manager.cached_data:
        table_data.append({
            "Timestamp": item.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "Source": item.source.value.title(),
            "Author": item.author,
            "Content": item.content[:100] + "..." if len(item.content) > 100 else item.content,
            "Tickers": ", ".join(item.ticker_mentions),
            "Sentiment": f"{item.sentiment_score:.2f}",
            "Engagement": item.engagement_score,
            "Risk Level": item.risk_indicators.get("risk_level", "LOW"),
            "Risk Score": item.risk_indicators.get("risk_score", 0)
        })
    
    df = pd.DataFrame(table_data)
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    
    with col1:
        source_filter = st.selectbox(
            "Filter by Source",
            ["All"] + list(df["Source"].unique())
        )
    
    with col2:
        risk_filter = st.selectbox(
            "Filter by Risk Level",
            ["All"] + list(df["Risk Level"].unique())
        )
    
    with col3:
        min_engagement = st.number_input(
            "Min Engagement Score",
            min_value=0,
            value=0
        )
    
    # Apply filters
    filtered_df = df.copy()
    
    if source_filter != "All":
        filtered_df = filtered_df[filtered_df["Source"] == source_filter]
    
    if risk_filter != "All":
        filtered_df = filtered_df[filtered_df["Risk Level"] == risk_filter]
    
    if min_engagement > 0:
        filtered_df = filtered_df[filtered_df["Engagement"] >= min_engagement]
    
    # Display table
    st.dataframe(
        filtered_df,
        use_container_width=True,
        column_config={
            "Risk Level": st.column_config.TextColumn(
                "Risk Level",
                help="Risk level based on pump indicators"
            ),
            "Sentiment": st.column_config.NumberColumn(
                "Sentiment",
                help="Sentiment score (-1 to 1)",
                format="%.2f"
            )
        }
    )
    
    # Export option
    if st.button("📥 Export Data to JSON"):
        export_data = [
            {
                "timestamp": item.timestamp.isoformat(),
                "source": item.source.value,
                "content": item.content,
                "author": item.author,
                "tickers": item.ticker_mentions,
                "sentiment": item.sentiment_score,
                "engagement": item.engagement_score,
                "risk_indicators": item.risk_indicators,
                "metadata": item.metadata
            }
            for item in manager.cached_data
        ]
        
        json_str = json.dumps(export_data, indent=2)
        st.download_button(
            label="💾 Download JSON",
            data=json_str,
            file_name=f"multi_source_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )

def render_multi_source_alerts():
    """Render alerts based on multi-source data analysis"""
    manager = get_dashboard_multi_source_manager()
    
    if not manager.cached_data:
        return
    
    st.subheader("🚨 Multi-Source Alerts")
    
    # Find high-risk items
    high_risk_items = [
        item for item in manager.cached_data 
        if item.risk_indicators.get("risk_level") in ["HIGH", "CRITICAL"]
    ]
    
    if high_risk_items:
        st.error(f"🚨 {len(high_risk_items)} HIGH RISK items detected!")
        
        for item in high_risk_items[:5]:  # Show top 5
            with st.expander(f"⚠️ {item.source.value.title()} - {item.risk_indicators.get('risk_level')}"):
                st.write(f"**Author:** {item.author}")
                st.write(f"**Content:** {item.content}")
                st.write(f"**Tickers:** {', '.join(item.ticker_mentions)}")
                st.write(f"**Risk Score:** {item.risk_indicators.get('risk_score', 0)}")
                st.write(f"**Keywords:** {', '.join(item.risk_indicators.get('pump_keywords', []))}")
                st.write(f"**Engagement:** {item.engagement_score}")
                st.write(f"**Timestamp:** {item.timestamp}")
    else:
        st.success("✅ No high-risk items detected in current data")

def render_multi_source_dashboard():
    """Render complete multi-source dashboard section"""
    st.markdown("---")
    st.title("🌐 Multi-Source Intelligence Platform")
    
    tabs = st.tabs([
        "📊 Overview", 
        "📈 Statistics", 
        "📋 Data Table", 
        "🚨 Alerts"
    ])
    
    with tabs[0]:
        render_multi_source_overview()
    
    with tabs[1]:
        render_multi_source_statistics()
    
    with tabs[2]:
        render_multi_source_data_table()
    
    with tabs[3]:
        render_multi_source_alerts()

# Test function
def test_multi_source_integration():
    """Test the multi-source integration"""
    st.title("🧪 Multi-Source Integration Test")
    
    manager = get_dashboard_multi_source_manager()
    
    if st.button("Test Initialize"):
        success = manager.initialize_collector()
        st.write(f"Initialize result: {success}")
    
    if st.button("Test Collect (1 min)"):
        with st.spinner("Testing collection..."):
            data = manager.collect_data_sync(1)
            st.write(f"Collected {len(data)} items")
            
            if data:
                sample = data[0]
                st.json({
                    "source": sample.source.value,
                    "content": sample.content[:100],
                    "author": sample.author,
                    "tickers": sample.ticker_mentions,
                    "risk_level": sample.risk_indicators.get("risk_level")
                })

if __name__ == "__main__":
    test_multi_source_integration()