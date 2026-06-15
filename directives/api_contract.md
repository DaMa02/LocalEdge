# LocalEdge API Contract

This directive documents all API endpoints exposed by the LocalEdge backend.

---

## Base URL

```
http://localhost:8000
```

---

## Endpoints

### GET /api/health

Health check endpoint.

**Response:**
```json
{
  "status": "ok"
}
```

---

### GET /api/search_places

Search for nearby places.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `lat` | float | Yes | Latitude of center point |
| `lng` | float | Yes | Longitude of center point |
| `radius` | int | No | Search radius in meters (default: 1000) |
| `type` | string | No | Place type: `restaurant`, `bar`, `cafe` (default: restaurant) |

**Response:**
```json
{
  "places": [
    {
      "place_id": "ChIJ...",
      "name": "Restaurant Name",
      "lat": 41.9028,
      "lng": 12.4964,
      "rating": 4.5,
      "user_ratings_total": 150,
      "price_level": "PRICE_LEVEL_MODERATE"
    }
  ]
}
```

---

### POST /api/analyze

Analyze a target place against competitors in the zone.

**Request Body:**
```json
{
  "lat": 41.9028,
  "lng": 12.4964,
  "radius": 800,
  "type": "restaurant",
  "target_place_id": "ChIJ...",
  "excluded_place_ids": ["ChIJabc...", "ChIJxyz..."]
}
```

`excluded_place_ids` (optional, default `[]`): competitor place_ids deselected in
the UI; they are removed from the zone before analysis.

**Response:**
```json
{
  "target_place": {
    "place_id": "ChIJ...",
    "name": "Restaurant Name",
    "lat": 41.9028,
    "lng": 12.4964,
    "rating": 4.5,
    "user_ratings_total": 150,
    "price_level": "PRICE_LEVEL_MODERATE",
    "formatted_address": "Via Example 1, Rome"
  },
  "zone_summary": {
    "avg_rating": 4.2,
    "avg_price_numeric": 2.1,
    "n_places": 15,
    "total_reviews": 2500
  },
  "topic_gaps": [
    {
      "topic": "food_quality",
      "avg_rating_topic": 4.6,
      "gap_vs_zone": 0.35,
      "n_reviews_topic": 25
    }
  ],
  "sample_reviews": [
    {
      "rating": 5,
      "text": "Great food and service!",
      "author_name": "John D.",
      "relative_time_description": "a week ago"
    }
  ],
  "blue_ocean": {
    "price_positioning": {
      "position": "competitive",
      "target_price_level": 2,
      "zone_avg_price_level_numeric": 2.1
    },
    "service_opportunities": [],
    "dietary_opportunities": [],
    "topic_strengths": []
  },
  "ai_report": "# Executive Summary\n\n...",
  "ai_model": "deepseek/deepseek-v4-flash",
  "ai_provider": "openrouter"
}
```

`ai_model` / `ai_provider` identify which LLM produced the report (the routing
gateway tries the configured chain and reports the one that answered). On total
LLM failure they are `"none"` and `ai_report` carries a friendly fallback message.

---

### POST /api/compare

Head-to-head comparison of two businesses (A vs B) within the same zone.

**Request Body:**
```json
{
  "lat": 41.9028,
  "lng": 12.4964,
  "radius": 800,
  "type": "restaurant",
  "place_id_a": "ChIJaaa...",
  "place_id_b": "ChIJbbb...",
  "excluded_place_ids": []
}
```

**Response:**
```json
{
  "analysis_a": { "...": "same shape as /api/analyze response" },
  "analysis_b": { "...": "same shape as /api/analyze response" },
  "comparison_report": "# ⚔️ Head-to-Head: ...",
  "ai_model": "deepseek/deepseek-v4-flash",
  "ai_provider": "openrouter"
}
```

---

## Price Level Values

| API Value | Display | Numeric |
|-----------|---------|---------|
| `PRICE_LEVEL_FREE` | Free | 0 |
| `PRICE_LEVEL_INEXPENSIVE` | $ | 1 |
| `PRICE_LEVEL_MODERATE` | $$ | 2 |
| `PRICE_LEVEL_EXPENSIVE` | $$$ | 3 |
| `PRICE_LEVEL_VERY_EXPENSIVE` | $$$$ | 4 |

---

## Topics

- `food_quality` - Food taste, freshness, quality
- `service` - Staff, waiters, speed
- `ambience` - Atmosphere, decor, noise
- `price_value` - Value for money
- `location` - Accessibility, parking
- `other` - Uncategorized
