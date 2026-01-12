"""
Outscraper Reviews API integration for LocalEdge.

Fetches more reviews than Google Places API limit (5) by using Outscraper.
Outscraper free tier: 500 reviews/month.

API docs: https://outscraper.com/google-maps-reviews-api/
"""

import httpx
from typing import Optional
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import get_outscraper_key


OUTSCRAPER_API_BASE = "https://api.outscraper.com"


async def fetch_reviews(
    place_id: str,
    limit: int = 30,
    sort: str = "newest"
) -> list[dict]:
    """
    Fetch reviews for a place using Outscraper API.
    
    Args:
        place_id: Google Place ID
        limit: Maximum number of reviews to fetch (default 30)
        sort: Sort order - "newest", "highest_rating", "lowest_rating", "relevant"
        
    Returns:
        List of review dictionaries with: rating, text, author_name, time
    """
    api_key = get_outscraper_key()
    
    if not api_key:
        return []
    
    headers = {
        "X-API-KEY": api_key
    }
    
    params = {
        "query": place_id,
        "reviewsLimit": limit,
        "sort": sort,
        "language": "en",
        "async": "false"  # Synchronous request for simplicity
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{OUTSCRAPER_API_BASE}/maps/reviews-v3",
                headers=headers,
                params=params,
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            print(f"Outscraper API error: {e}")
            return []
    
    # Parse Outscraper response format
    reviews = []
    
    # Outscraper returns data in a specific format
    if isinstance(data, dict) and "data" in data:
        places_data = data["data"]
    elif isinstance(data, list):
        places_data = data
    else:
        return []
    
    for place in places_data:
        if not isinstance(place, dict):
            continue
            
        place_reviews = place.get("reviews_data", [])
        
        for review in place_reviews:
            reviews.append({
                "rating": review.get("review_rating", 0),
                "text": review.get("review_text", ""),
                "author_name": review.get("author_title", ""),
                "relative_time_description": review.get("review_datetime_utc", ""),
                "time": review.get("review_timestamp", 0)
            })
    
    return reviews


async def fetch_reviews_diverse(
    place_id: str,
    total_limit: int = 30
) -> list[dict]:
    """
    Fetch reviews with diverse star ratings by combining multiple sort orders.
    
    This fetches a mix of newest, highest-rated, and lowest-rated reviews
    to provide a balanced view of customer feedback.
    
    Args:
        place_id: Google Place ID
        total_limit: Total number of reviews to fetch (split across sorts)
        
    Returns:
        List of review dictionaries with diverse ratings
    """
    api_key = get_outscraper_key()
    
    if not api_key:
        return []
    
    # Split the limit across different sort types
    # Focus more on newest (to see current state) and lowest (to find issues)
    limits = {
        "newest": total_limit // 2,           # 50% newest
        "lowest_rating": total_limit // 3,    # 33% lowest (problems)
        "highest_rating": total_limit // 6    # 17% highest (strengths)
    }
    
    all_reviews = []
    seen_texts = set()  # Deduplicate by review text
    
    for sort_type, limit in limits.items():
        if limit < 1:
            limit = 1
            
        reviews = await fetch_reviews(place_id, limit, sort_type)
        
        for review in reviews:
            # Deduplicate
            text_key = (review.get("text", "")[:100], review.get("rating"))
            if text_key not in seen_texts:
                seen_texts.add(text_key)
                all_reviews.append(review)
    
    # Sort by time (newest first) for consistent ordering
    all_reviews.sort(key=lambda r: r.get("time", 0), reverse=True)
    
    return all_reviews[:total_limit]


async def is_outscraper_available() -> bool:
    """Check if Outscraper API key is configured."""
    return bool(get_outscraper_key())
