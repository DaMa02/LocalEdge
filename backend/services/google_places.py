"""
Google Places API (New) integration for LocalEdge.

Handles all interactions with Google Places API:
- Nearby search
- Place details with reviews and service attributes

Service attributes (takeout / delivery / dine-in / reservable / vegetarian) are
requested in the details field mask so the zone "service mix" and blue-ocean
opportunity detection have data to work with.
"""

import asyncio
import httpx
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import get_google_maps_key
from services.http_util import request_with_retry
from services.cache import TTLCache


# Google Places API (New) base URL
PLACES_API_BASE = "https://places.googleapis.com/v1"

# Cache details (with reviews) and search results to avoid re-paying per call.
_details_cache = TTLCache()
_search_cache = TTLCache()

# Limit how many competitor detail requests run at once (politeness + safety).
_DETAIL_CONCURRENCY = 6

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

    Returns:
        List of place dictionaries with: place_id, name, lat, lng, rating,
        user_ratings_total, price_level
    """
    cache_key = f"{lat:.6f}|{lng:.6f}|{radius}|{place_type}|{max_results}"
    cached = _search_cache.get(cache_key)
    if cached is not None:
        return cached

    api_key = get_google_maps_key()

    request_body = {
        "includedTypes": [place_type],
        "maxResultCount": max_results,
        "locationRestriction": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": float(radius),
            }
        },
    }

    # Field mask for the fields we need (kept lean to control cost).
    field_mask = (
        "places.id,places.displayName,places.location,places.rating,"
        "places.userRatingCount,places.priceLevel"
    )

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": field_mask,
    }

    async with httpx.AsyncClient() as client:
        response = await request_with_retry(
            client,
            "POST",
            f"{PLACES_API_BASE}/places:searchNearby",
            json=request_body,
            headers=headers,
            timeout=30.0,
        )
        data = response.json()

    places = []
    for place in data.get("places", []):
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
            "price_level": price_level,
        })

    _search_cache.set(cache_key, places)
    return places


async def get_place_details(
    place_id: str,
    reviews_limit: int = 30,
    use_outscraper: bool = False,
) -> dict:
    """
    Get detailed information about a place including reviews and service attributes.

    Reviews:
        - If ``use_outscraper`` is True and an Outscraper key is configured,
          fetch up to ``reviews_limit`` reviews with diverse ratings.
        - Otherwise use Google's reviews (max 5). Outscraper is intentionally
          reserved for the target place to preserve the free quota.

    Returns:
        Dictionary with place details, reviews, and boolean service attributes
        (takeout, delivery, dine_in, reservable, serves_vegetarian_food).
    """
    from services.outscraper_reviews import fetch_reviews_diverse, is_outscraper_available

    cache_key = f"{place_id}|outscraper={use_outscraper}"
    cached = _details_cache.get(cache_key)
    if cached is not None:
        return cached

    api_key = get_google_maps_key()

    # Field mask now includes the service attributes used by the analysis layer.
    field_mask = (
        "id,displayName,formattedAddress,location,rating,userRatingCount,"
        "priceLevel,reviews,takeout,delivery,dineIn,reservable,servesVegetarianFood"
    )

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": field_mask,
    }

    async with httpx.AsyncClient() as client:
        response = await request_with_retry(
            client,
            "GET",
            f"{PLACES_API_BASE}/places/{place_id}",
            headers=headers,
            timeout=30.0,
        )
        data = response.json()

    # Reviews: Outscraper only for the target place (quota-friendly).
    reviews: list[dict] = []
    if use_outscraper and await is_outscraper_available():
        try:
            reviews = await fetch_reviews_diverse(place_id, reviews_limit)
            print(f"Fetched {len(reviews)} reviews from Outscraper for {place_id}")
        except Exception as e:
            print(f"Outscraper error, falling back to Google: {e}")
            reviews = []
        if not reviews:
            # Make the silent degradation observable (misconfig / quota / API drift).
            print(f"Outscraper returned 0 reviews for {place_id}; falling back to Google reviews")

    # Fallback (and default for competitors): Google's reviews.
    if not reviews:
        for review in data.get("reviews", []):
            reviews.append({
                "rating": review.get("rating", 0),
                "text": review.get("text", {}).get("text", ""),
                "author_name": review.get("authorAttribution", {}).get("displayName", ""),
                "relative_time_description": review.get("relativePublishTimeDescription", ""),
            })

    location = data.get("location", {})
    price_level = data.get("priceLevel", "PRICE_LEVEL_UNSPECIFIED")

    details = {
        "place_id": place_id,
        "name": data.get("displayName", {}).get("text", "Unknown"),
        "formatted_address": data.get("formattedAddress", ""),
        "lat": location.get("latitude", 0),
        "lng": location.get("longitude", 0),
        "rating": data.get("rating", 0),
        "user_ratings_total": data.get("userRatingCount", 0),
        "price_level": price_level,
        # Service attributes (may be absent for some places -> left as None).
        "takeout": data.get("takeout"),
        "delivery": data.get("delivery"),
        "dine_in": data.get("dineIn"),
        "reservable": data.get("reservable"),
        "serves_vegetarian_food": data.get("servesVegetarianFood"),
        "reviews": reviews,
    }
    _details_cache.set(cache_key, details)
    return details


async def get_places_with_reviews(
    lat: float,
    lng: float,
    radius: int,
    place_type: str,
    max_places: int = 20,
) -> list[dict]:
    """
    Get nearby competitor places with Google reviews and service attributes.

    Detail requests run concurrently (bounded) for speed. Outscraper is NOT used
    here — competitors rely on Google's reviews; the richer Outscraper fetch is
    reserved for the target place by the caller.
    """
    nearby_places = await search_nearby(lat, lng, radius, place_type, max_places)

    semaphore = asyncio.Semaphore(_DETAIL_CONCURRENCY)

    async def _fetch(place: dict) -> dict:
        async with semaphore:
            try:
                return await get_place_details(place["place_id"], use_outscraper=False)
            except Exception as e:
                print(f"Error fetching details for {place['place_id']}: {e}")
                # Return a copy with the expected keys; never mutate the (cached)
                # search-result dict in place.
                return {
                    **place,
                    "reviews": [],
                    "takeout": None,
                    "delivery": None,
                    "dine_in": None,
                    "reservable": None,
                    "serves_vegetarian_food": None,
                }

    results = await asyncio.gather(*[_fetch(p) for p in nearby_places])
    return list(results)
