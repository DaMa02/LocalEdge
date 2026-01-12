"""
LocalEdge Backend API

FastAPI application providing endpoints for:
- Health check
- Nearby places search
- Place analysis with AI report
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from services.google_places import search_nearby, get_places_with_reviews, get_place_details
from services.analysis import analyze_zone
from services.ai_report import generate_report


app = FastAPI(
    title="LocalEdge API",
    description="Local competitive analysis API",
    version="1.0.0"
)

# CORS configuration for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class AnalyzeRequest(BaseModel):
    lat: float
    lng: float
    radius: int
    type: str
    target_place_id: str


class PlaceResponse(BaseModel):
    place_id: str
    name: str
    lat: float
    lng: float
    rating: float
    user_ratings_total: int
    price_level: str


class SearchPlacesResponse(BaseModel):
    places: list[PlaceResponse]


class HealthResponse(BaseModel):
    status: str


# Endpoints
@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/api/search_places", response_model=SearchPlacesResponse)
async def search_places_endpoint(
    lat: float = Query(..., description="Latitude of center point"),
    lng: float = Query(..., description="Longitude of center point"),
    radius: int = Query(1000, description="Search radius in meters"),
    type: str = Query("restaurant", description="Place type: restaurant, bar, cafe")
):
    """
    Search for nearby places.
    
    Returns list of places with basic info (no reviews).
    """
    try:
        places = await search_nearby(lat, lng, radius, type)
        return {"places": places}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze")
async def analyze_place_endpoint(request: AnalyzeRequest):
    """
    Analyze a target place against competitors in the zone.
    
    Returns:
    - target_place: Details of the target place
    - zone_summary: Aggregate stats for the zone
    - topic_gaps: Topic-level performance comparison
    - sample_reviews: Sample reviews from target place
    - blue_ocean: Identified opportunities
    - ai_report: AI-generated Markdown report
    """
    try:
        # Fetch all places with reviews
        all_places = await get_places_with_reviews(
            request.lat,
            request.lng,
            request.radius,
            request.type
        )
        
        # Find target place
        target_place = None
        for place in all_places:
            if place["place_id"] == request.target_place_id:
                target_place = place
                break
        
        # If target not in nearby results, fetch it separately
        if target_place is None:
            target_place = await get_place_details(request.target_place_id)
            all_places.append(target_place)
        
        # Perform analysis
        analysis = await analyze_zone(target_place, all_places)
        
        # Generate AI report
        ai_report = await generate_report(
            target_place,
            analysis["zone_summary"],
            analysis["topic_gaps"],
            analysis["blue_ocean"],
            analysis["sample_reviews"]
        )
        
        # Build response
        return {
            "target_place": {
                "place_id": target_place["place_id"],
                "name": target_place["name"],
                "lat": target_place.get("lat", 0),
                "lng": target_place.get("lng", 0),
                "rating": target_place.get("rating", 0),
                "user_ratings_total": target_place.get("user_ratings_total", 0),
                "price_level": target_place.get("price_level", ""),
                "formatted_address": target_place.get("formatted_address", "")
            },
            "zone_summary": analysis["zone_summary"],
            "topic_gaps": analysis["topic_gaps"],
            "sample_reviews": analysis["sample_reviews"],
            "blue_ocean": analysis["blue_ocean"],
            "ai_report": ai_report
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/search_location")
async def search_location_endpoint(
    q: str = Query(..., description="Search query")
):
    """
    Optional: Search for a location by text query.
    
    This is a fallback if the frontend autocomplete needs server-side search.
    """
    # This endpoint is optional - the frontend uses the client-side autocomplete
    return {"results": [], "message": "Use client-side Places Autocomplete widget"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
