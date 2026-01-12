"""
AI Report generation using Gemini API.

Generates structured Markdown reports based on analysis data.
"""

import httpx
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import get_gemini_key


GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_MODEL = "gemini-2.0-flash"


def build_report_prompt(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: list[dict],
    blue_ocean: dict,
    sample_reviews: list[dict]
) -> str:
    """
    Build the prompt for Gemini to generate a competitive analysis report.
    
    Args:
        target_place: Target place details
        zone_summary: Zone summary statistics
        topic_gaps: Topic gap analysis
        blue_ocean: Blue ocean opportunities
        sample_reviews: Sample reviews from target place
        
    Returns:
        Prompt string for Gemini
    """
    # Format sample reviews
    reviews_text = ""
    for i, review in enumerate(sample_reviews[:3], 1):
        reviews_text += f"{i}. Rating: {review.get('rating', 'N/A')}/5\n"
        reviews_text += f"   \"{review.get('text', 'No text')[:200]}...\"\n\n"
    
    # Format topic gaps
    gaps_text = ""
    for gap in topic_gaps[:5]:
        sign = "+" if gap["gap_vs_zone"] > 0 else ""
        gaps_text += f"- {gap['topic'].replace('_', ' ').title()}: {sign}{gap['gap_vs_zone']:.2f} vs zone ({gap['n_reviews_topic']} reviews)\n"
    
    # Format blue ocean opportunities
    opportunities_text = ""
    if blue_ocean.get("price_positioning"):
        pp = blue_ocean["price_positioning"]
        opportunities_text += f"- Price Position: {pp['position'].replace('_', ' ').title()}\n"
    
    for opp in blue_ocean.get("service_opportunities", [])[:3]:
        opportunities_text += f"- Service: {opp['label']} (zone share: {opp['zone_share']*100:.0f}%)\n"
    
    for strength in blue_ocean.get("topic_strengths", [])[:3]:
        opportunities_text += f"- Strength: {strength['topic'].replace('_', ' ').title()} ({strength['gap_vs_zone']:+.2f})\n"
    
    prompt = f"""You are a local business competitive analyst. Generate a concise, actionable report for the following place.

**Target Business:**
- Name: {target_place.get('name', 'Unknown')}
- Rating: {target_place.get('rating', 'N/A')}/5 ({target_place.get('user_ratings_total', 0)} reviews)
- Address: {target_place.get('formatted_address', 'Unknown')}

**Zone Summary:**
- {zone_summary.get('n_places', 0)} competitors in area
- Zone average rating: {zone_summary.get('avg_rating', 0):.1f}/5
- Zone average price level: {zone_summary.get('avg_price_numeric', 0):.1f}/4

**Topic Performance vs Zone:**
{gaps_text if gaps_text else "No topic data available"}

**Identified Opportunities:**
{opportunities_text if opportunities_text else "No specific opportunities identified"}

**Sample Customer Reviews:**
{reviews_text if reviews_text else "No reviews available"}

---

Generate a Markdown report with these sections:
1. **Executive Summary** (2-3 sentences)
2. **Competitive Position** (where this business stands vs competitors)
3. **Key Strengths** (based on topic gaps and reviews)
4. **Improvement Areas** (topics where rating is below zone)
5. **Strategic Recommendations** (3-5 actionable items)

Keep the report professional, data-driven, and under 500 words. Use English only.
"""
    
    return prompt


async def generate_report(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: list[dict],
    blue_ocean: dict,
    sample_reviews: list[dict]
) -> str:
    """
    Generate an AI report using Gemini API.
    
    Args:
        target_place: Target place details
        zone_summary: Zone summary statistics
        topic_gaps: Topic gap analysis
        blue_ocean: Blue ocean opportunities
        sample_reviews: Sample reviews
        
    Returns:
        Markdown formatted report string
    """
    api_key = get_gemini_key()
    
    prompt = build_report_prompt(
        target_place,
        zone_summary,
        topic_gaps,
        blue_ocean,
        sample_reviews
    )
    
    request_body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1024,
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
    
    # Extract generated text
    try:
        generated_text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        generated_text = "# Report Generation Failed\n\nUnable to generate report. Please try again."
    
    return generated_text
