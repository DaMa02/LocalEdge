"""
Google Places API (New) integration for LocalEdge.

Handles all interactions with Google Places API:
- Nearby search
- Place details with reviews
"""

import httpx
from typing import Optional
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import get_google_maps_key


# Google Places API (New) base URL
PLACES_API_BASE = "https://places.googleapis.com/v1"

# Price level mapping from API enum to numeric
PRICE_LEVEL_MAP = {
    "PRICE_LEVEL_UNSPECIFIED": None,
    "PRICE_LEVEL_FREE": 0,
    "PRICE_LEVEL_INEXPENSIVE": 1,
    "PRICE_LEVEL_MODERATE": 2,
    "PRICE_LEVEL_EXPENSIVE": 3,
    "PRICE_LEVEL_VERY_EXPENSIVE": 4,
}


async def search_nearby(
    lat: float,
    lng: float,
    radius: int,
    place_type: str,
    max_results: int = 20
) -> list[dict]:
    """
    Search for nearby places using Google Places API (New).
    
    Args:
        lat: Latitude of center point
        lng: Longitude of center point
        radius: Search radius in meters
        place_type: Type of place (restaurant, bar, cafe)
        max_results: Maximum number of results to return
        
    Returns:
        List of place dictionaries with: place_id, name, lat, lng, rating, 
        user_ratings_total, price_level
    """
    api_key = get_google_maps_key()
    
    # Build request body for searchNearby
    request_body = {
        "includedTypes": [place_type],
        "maxResultCount": max_results,
        "locationRestriction": {
            "circle": {
                "center": {
                    "latitude": lat,
                    "longitude": lng
                },
                "radius": float(radius)
            }
        }
    }
    
    # Field mask for the fields we need
    field_mask = "places.id,places.displayName,places.location,places.rating,places.userRatingCount,places.priceLevel"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": field_mask
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{PLACES_API_BASE}/places:searchNearby",
            json=request_body,
            headers=headers,
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()
    
    # Transform response to our format
    places = []
    for place in data.get("places", []):
        # Extract place_id from resource name (format: places/PLACE_ID)
        resource_name = place.get("id", "")
        place_id = resource_name if "/" not in resource_name else resource_name.split("/")[-1]
        
        location = place.get("location", {})
        price_level = place.get("priceLevel", "PRICE_LEVEL_UNSPECIFIED")
        
        places.append({
            "place_id": place_id,
            "name": place.get("displayName", {}).get("text", "Unknown"),
            "lat": location.get("latitude", 0),
            "lng": location.get("longitude", 0),
            "rating": place.get("rating", 0),
            "user_ratings_total": place.get("userRatingCount", 0),
            "price_level": price_level
        })
    
    return places


async def get_place_details(place_id: str, reviews_limit: int = 30) -> dict:
    """
    Get detailed information about a place including reviews.
    
    Uses Outscraper API for reviews if available (supports 30+ reviews with
    diverse star ratings). Falls back to Google Places API (5 reviews max).
    
    Args:
        place_id: Google Place ID
        reviews_limit: Maximum number of reviews to fetch (default 30)
        
    Returns:
        Dictionary with place details and reviews
    """
    from services.outscraper_reviews import fetch_reviews_diverse, is_outscraper_available
    
    api_key = get_google_maps_key()
    
    # Field mask - fetch reviews from Google only if Outscraper not available
    field_mask = (
        "id,displayName,formattedAddress,location,rating,userRatingCount,"
        "priceLevel,reviews"
    )
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": field_mask
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{PLACES_API_BASE}/places/{place_id}",
            headers=headers,
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()
    
    # Try to get reviews from Outscraper for diverse star ratings
    reviews = []
    outscraper_available = await is_outscraper_available()
    
    if outscraper_available:
        try:
            reviews = await fetch_reviews_diverse(place_id, reviews_limit)
            print(f"Fetched {len(reviews)} reviews from Outscraper for {place_id}")
        except Exception as e:
            print(f"Outscraper error, falling back to Google: {e}")
            reviews = []
    
    # Fallback to Google Places API reviews if Outscraper didn't return any
    if not reviews:
        for review in data.get("reviews", []):
            reviews.append({
                "rating": review.get("rating", 0),
                "text": review.get("text", {}).get("text", ""),
                "author_name": review.get("authorAttribution", {}).get("displayName", ""),
                "relative_time_description": review.get("relativePublishTimeDescription", "")
            })
    
    location = data.get("location", {})
    price_level = data.get("priceLevel", "PRICE_LEVEL_UNSPECIFIED")
    
    return {
        "place_id": place_id,
        "name": data.get("displayName", {}).get("text", "Unknown"),
        "formatted_address": data.get("formattedAddress", ""),
        "lat": location.get("latitude", 0),
        "lng": location.get("longitude", 0),
        "rating": data.get("rating", 0),
        "user_ratings_total": data.get("userRatingCount", 0),
        "price_level": price_level,
        "reviews": reviews
    }


async def get_places_with_reviews(
    lat: float,
    lng: float,
    radius: int,
    place_type: str,
    max_places: int = 20
) -> list[dict]:
    """
    Get nearby places with their reviews.
    
    This combines search_nearby and get_place_details to get
    full information including reviews for analysis.
    
    Args:
        lat: Latitude of center point
        lng: Longitude of center point
        radius: Search radius in meters
        place_type: Type of place
        max_places: Maximum number of places to fetch
        
    Returns:
        List of places with full details and reviews
    """
    # First, search for nearby places
    nearby_places = await search_nearby(lat, lng, radius, place_type, max_places)
    
    # Then fetch details for each place
    places_with_reviews = []
    for place in nearby_places:
        try:
            details = await get_place_details(place["place_id"])
            places_with_reviews.append(details)
        except Exception as e:
            # Log error but continue with other places
            print(f"Error fetching details for {place['place_id']}: {e}")
            # Add place without reviews
            place["reviews"] = []
            places_with_reviews.append(place)
    
    return places_with_reviews
