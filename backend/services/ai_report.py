# services/ai_report.py
"""
AI Report generation using Gemini API.

Generates structured Markdown reports with clean formatting.
"""

import json
import httpx
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import get_gemini_key


GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_MODEL = "gemini-2.0-flash"


def _format_price_level(level: str | None) -> str:
    """Convert technical price level to natural language."""
    if not level:
        return "Unknown"
    curr_map = {
        "PRICE_LEVEL_FREE": "Free",
        "PRICE_LEVEL_INEXPENSIVE": "Inexpensive ($)",
        "PRICE_LEVEL_MODERATE": "Moderate ($$)",
        "PRICE_LEVEL_EXPENSIVE": "Expensive ($$$)",
        "PRICE_LEVEL_VERY_EXPENSIVE": "Very Expensive ($$$$)",
    }
    return curr_map.get(level, level)


def build_payload_for_ai(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: list,
    reviews_for_ai: list,
    blue_ocean: dict,
) -> dict:
    """Build a compact JSON payload for Gemini."""
    # Filter out topic gaps with 0 reviews
    filtered_topics = [t for t in topic_gaps if t.get("n_reviews_topic", 0) > 0]
    
    # Filter out empty opportunities
    filtered_blue_ocean = {
        "price_positioning": blue_ocean.get("price_positioning"),
        "service_opportunities": [o for o in blue_ocean.get("service_opportunities", []) if o],
        "dietary_opportunities": [o for o in blue_ocean.get("dietary_opportunities", []) if o],
        "topic_strengths": [t for t in blue_ocean.get("topic_strengths", []) if t],
    }
    
    return {
        "target": {
            "name": target_place.get("name"),
            "rating": target_place.get("rating"),
            "user_ratings_total": target_place.get("user_ratings_total"),
            "price_level": _format_price_level(target_place.get("price_level")),
            "formatted_address": target_place.get("formatted_address"),
        },
        "zone": {
            "avg_rating": zone_summary.get("avg_rating"),
            "avg_price_numeric": zone_summary.get("avg_price_numeric"),
            "n_places": zone_summary.get("n_places"),
            "total_reviews": zone_summary.get("total_reviews"),
        },
        "topics": filtered_topics,
        "reviews": reviews_for_ai[:8],  # Limit to 8 reviews
        "blue_ocean": filtered_blue_ocean,
    }


def build_report_prompt(payload: dict) -> str:
    """Build a focused prompt for clean Markdown output."""
    
    prompt = f"""You are a sophisticated local business consultant. Generate a premium, high-impact analysis report.

INPUT DATA:
{json.dumps(payload, ensure_ascii=False, default=str, indent=2)}

STYLE GUIDELINES:
1. **Tone**: Professional, encouraging, and authoritative.
2. **Formatting**: 
   - Use **# H1 Headers** for main sections (e.g., # Executive Summary).
   - Use **## H2 Headers** for subsections.
   - Use **Bold** for key insights and numbers.
3. **Language**: 
   - Use natural language "Inexpensive" instead of technical codes like "PRICE_LEVEL_...". 
   - Write clearly and concisely.
4. **Structure**: Follow the exact structure below.

OUTPUT STRUCTURE:

# Executive Summary
3-4 punchy bullet points with key findings. Focus on the "So What?".

---

# 🏆 Competitive Position
A compelling paragraph calculating exactly where the business stands. 
- Compare rating ({payload['target']['rating']}) vs zone average.
- Discuss price positioning accurately.
- Mention specific differentiators.

---

# 💪 Core Strengths
Bullet list of 2-4 major specific strengths. What does this place do better than anyone else?

---

# ⚠️ Areas for Improvement
Bullet list of 2-3 specific, actionable weaknesses derived from reviews or topic gaps.

---

# 🚀 Priority Action Plan

| Action | Strategic Rationale | Effort | Impact |
|--------|---------------------|--------|--------|
| [Action Name] | [Why this matters based on data] | Low/Med/High | Low/Med/High |

3-5 high-impact rows.

---

# 🌊 Blue Ocean Opportunities
*(Only include if opportunities exist in data)*
- **Price**: Is there a gap?
- **Service**: What services are missing in the area?

END OF REPORT
"""
    return prompt


async def generate_report(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: list[dict],
    blue_ocean: dict,
    sample_reviews: list[dict]
) -> str:
    """Generate an AI report using Gemini API."""
    api_key = get_gemini_key()

    payload = build_payload_for_ai(
        target_place,
        zone_summary,
        topic_gaps,
        sample_reviews,
        blue_ocean
    )

    prompt = build_report_prompt(payload)

    request_body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.5,  # Lower for more consistent output
            "maxOutputTokens": 1500,
            "topP": 0.9
        }
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{GEMINI_API_BASE}/models/{GEMINI_MODEL}:generateContent",
            params={"key": api_key},
            json=request_body,
            timeout=60.0
        )
        response.raise_for_status()
        data = response.json()

    try:
        generated_text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        generated_text = "# Report Generation Failed\n\nUnable to generate report. Please try again."

    return generated_text
