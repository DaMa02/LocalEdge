"""
LocalEdge Backend API

FastAPI application providing endpoints for:
- Health check
- Nearby places search
- Place analysis with AI report
"""

import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from services.google_places import search_nearby, get_places_with_reviews, get_place_details
from services.analysis import analyze_zone
from services.ai_report import generate_report, generate_comparison


app = FastAPI(
    title="LocalEdge API",
    description="Local competitive analysis API",
    version="1.0.0"
)

# CORS: localhost by default; override in deployment via CORS_ALLOW_ORIGINS
# (comma-separated list of allowed frontend origins).
_DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
_cors_origins = [
    o.strip()
    for o in os.environ.get("CORS_ALLOW_ORIGINS", _DEFAULT_CORS_ORIGINS).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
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
    # Competitor place_ids the user deselected in the UI; excluded from analysis.
    excluded_place_ids: list[str] = []


class CompareRequest(BaseModel):
    lat: float
    lng: float
    radius: int
    type: str
    place_id_a: str
    place_id_b: str
    excluded_place_ids: list[str] = []


def _analysis_payload(target_place: dict, analysis: dict, ai_report: dict) -> dict:
    """Assemble the analysis response object (shared by /analyze and /compare)."""
    return {
        "target_place": {
            "place_id": target_place["place_id"],
            "name": target_place["name"],
            "lat": target_place.get("lat", 0),
            "lng": target_place.get("lng", 0),
            "rating": target_place.get("rating", 0),
            "user_ratings_total": target_place.get("user_ratings_total", 0),
            "price_level": target_place.get("price_level", ""),
            "formatted_address": target_place.get("formatted_address", ""),
        },
        "zone_summary": analysis["zone_summary"],
        "topic_gaps": analysis["topic_gaps"],
        "sample_reviews": analysis["sample_reviews"],
        "blue_ocean": analysis["blue_ocean"],
        "ai_report": ai_report["report"],
        "ai_model": ai_report["model"],
        "ai_provider": ai_report["provider"],
    }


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
        # Fetch competitors with their Google reviews + service attributes
        # (Outscraper is reserved for the target place to preserve quota).
        competitors = await get_places_with_reviews(
            request.lat,
            request.lng,
            request.radius,
            request.type
        )

        # Drop the target (if present among competitors) and any user-excluded
        # competitor before building the zone.
        excluded = set(request.excluded_place_ids or [])
        zone_places = [
            p for p in competitors
            if p["place_id"] != request.target_place_id
            and p["place_id"] not in excluded
        ]

        # Fetch the target separately with richer (Outscraper) reviews.
        target_place = await get_place_details(
            request.target_place_id, use_outscraper=True
        )
        zone_places.append(target_place)

        # Perform analysis
        analysis = await analyze_zone(target_place, zone_places)

        # Generate AI report (provider-agnostic gateway: OpenRouter -> Gemini)
        ai_report = await generate_report(
            target_place,
            analysis["zone_summary"],
            analysis["topic_gaps"],
            analysis["blue_ocean"],
            analysis["sample_reviews"]
        )

        return _analysis_payload(target_place, analysis, ai_report)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/compare")
async def compare_places_endpoint(request: CompareRequest):
    """
    Head-to-head comparison of two businesses (A vs B) in the same zone.

    Returns each business's full analysis plus a comparative AI report.
    """
    # Guard before the try so the 400 is not re-wrapped as a 500 below.
    if request.place_id_a == request.place_id_b:
        raise HTTPException(status_code=400, detail="place_id_a and place_id_b must differ")

    try:
        competitors = await get_places_with_reviews(
            request.lat, request.lng, request.radius, request.type
        )

        excluded = set(request.excluded_place_ids or [])
        targets = {request.place_id_a, request.place_id_b}
        # Shared zone excludes both targets and any user-deselected competitor.
        zone_base = [
            p for p in competitors
            if p["place_id"] not in targets and p["place_id"] not in excluded
        ]

        target_a = await get_place_details(request.place_id_a, use_outscraper=True)
        target_b = await get_place_details(request.place_id_b, use_outscraper=True)

        analysis_a = await analyze_zone(target_a, zone_base + [target_a])
        analysis_b = await analyze_zone(target_b, zone_base + [target_b])

        report_a = await generate_report(
            target_a, analysis_a["zone_summary"], analysis_a["topic_gaps"],
            analysis_a["blue_ocean"], analysis_a["sample_reviews"],
        )
        report_b = await generate_report(
            target_b, analysis_b["zone_summary"], analysis_b["topic_gaps"],
            analysis_b["blue_ocean"], analysis_b["sample_reviews"],
        )
        comparison = await generate_comparison(target_a, analysis_a, target_b, analysis_b)

        return {
            "analysis_a": _analysis_payload(target_a, analysis_a, report_a),
            "analysis_b": _analysis_payload(target_b, analysis_b, report_b),
            "comparison_report": comparison["report"],
            "ai_model": comparison["model"],
            "ai_provider": comparison["provider"],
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
