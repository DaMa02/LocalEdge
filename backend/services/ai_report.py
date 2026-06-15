# services/ai_report.py
"""
AI report generation.

Builds a compact JSON payload from the deterministic analysis and asks the
configured LLM (via the provider-agnostic gateway in ``services.llm``) to write
a clean Markdown strategic report. The model/provider used is returned alongside
the text so the UI can attribute the report.
"""

import json

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from services.llm import generate, LLMError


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
    """Build a compact JSON payload for the LLM."""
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
            # Total star ratings on the platform (can be in the thousands).
            "user_ratings_total": target_place.get("user_ratings_total"),
            # How many full review TEXTS were available for the qualitative /
            # topic analysis (the data source caps this, often at ~5).
            "reviews_analyzed": len(reviews_for_ai),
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


# System prompt: stable instructions, kept separate from the data so the model
# treats the payload as input rather than instructions.
REPORT_SYSTEM_PROMPT = """You are a sophisticated local business consultant. \
You produce premium, high-impact competitive analysis reports in clean GitHub-\
flavoured Markdown.

Rules:
- Tone: professional, encouraging, authoritative. Never invent data not present \
in the input; if a section has no supporting data, omit it.
- Formatting: '#' for main sections, '##' for subsections, '**bold**' for key \
insights and numbers. Use natural language for price levels (e.g. "Inexpensive"), \
never raw codes like PRICE_LEVEL_*.
- Always answer in the same language as the majority of the provided reviews \
(English, Italian or German). If unclear, default to English.
- Be concise and specific. Ground every claim in the input data.
- IMPORTANT — reviews vs. sample: `user_ratings_total` is the business's total \
number of star ratings (often large). `reviews_analyzed` is how many full review \
TEXTS were available for this qualitative analysis (the data source caps this, \
typically at ~5). A large `user_ratings_total` with a small `reviews_analyzed` is \
NORMAL and is NOT a weakness — never describe the business as having "few" or \
"limited" reviews based on `reviews_analyzed`. When topic confidence is low because \
the text sample is small, phrase it as "based on a sample of N reviews", and do not \
list the small sample as an area for improvement.
"""


def build_report_prompt(payload: dict) -> str:
    """Build the user message: the data plus the required output structure."""
    return f"""Generate the report for the following business.

INPUT DATA (JSON):
{json.dumps(payload, ensure_ascii=False, default=str, indent=2)}

OUTPUT STRUCTURE (follow exactly; omit a section if its data is absent):

# Executive Summary
3-4 punchy bullet points with the key findings. Focus on the "So what?".

---

# 🏆 Competitive Position
A compelling paragraph stating exactly where the business stands.
- Compare the target rating ({payload['target']['rating']}) vs the zone average.
- Discuss price positioning accurately.
- Mention specific differentiators.

---

# 💪 Core Strengths
Bullet list of 2-4 specific strengths. What does this place do better than anyone else?

---

# ⚠️ Areas for Improvement
Bullet list of 2-3 specific, actionable weaknesses derived from reviews or topic gaps.

---

# 🚀 Priority Action Plan

| Action | Strategic Rationale | Effort | Impact |
|--------|---------------------|--------|--------|
| [Action Name] | [Why this matters, based on the data] | Low/Med/High | Low/Med/High |

3-5 high-impact rows.

---

# 🌊 Blue Ocean Opportunities
*(Only include if opportunities exist in the data)*
- **Price**: Is there a gap?
- **Service**: What services are missing in the area?

END OF REPORT
"""


async def generate_report(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: list[dict],
    blue_ocean: dict,
    sample_reviews: list[dict],
) -> dict:
    """
    Generate an AI report via the configured LLM gateway.

    Returns:
        dict with ``report`` (Markdown str), ``model`` and ``provider``.
        On total failure the report carries a friendly error message so the
        rest of the analysis still renders.
    """
    payload = build_payload_for_ai(
        target_place, zone_summary, topic_gaps, sample_reviews, blue_ocean
    )
    prompt = build_report_prompt(payload)

    try:
        result = await generate(prompt, system=REPORT_SYSTEM_PROMPT)
        return {
            "report": result["text"],
            "model": result["model"],
            "provider": result["provider"],
        }
    except LLMError as exc:
        return {
            "report": (
                "# Report Generation Unavailable\n\n"
                "The AI report could not be generated (no LLM provider responded). "
                "The structured analysis below is still fully available.\n\n"
                f"*Details: {exc}*"
            ),
            "model": "none",
            "provider": "none",
        }


COMPARE_SYSTEM_PROMPT = """You are a sharp local-market analyst. You write a \
concise, decisive head-to-head comparison between two businesses competing in \
the same area, in clean GitHub-flavoured Markdown.

Rules:
- Be specific and grounded in the provided numbers; never invent data.
- Answer in the language of the majority of the reviews (English, Italian or \
German); default to English if unclear.
- Be balanced but decisive: it is fine to name a winner per dimension.
"""


def build_compare_prompt(payload_a: dict, payload_b: dict) -> str:
    """Build the user message for a two-business head-to-head comparison."""
    return f"""Compare these two businesses competing in the same zone.

BUSINESS A (JSON):
{json.dumps(payload_a, ensure_ascii=False, default=str, indent=2)}

BUSINESS B (JSON):
{json.dumps(payload_b, ensure_ascii=False, default=str, indent=2)}

OUTPUT STRUCTURE (Markdown):

# ⚔️ Head-to-Head: {payload_a['target'].get('name')} vs {payload_b['target'].get('name')}

A 2-3 sentence overview of how the two stack up.

---

# 📊 Scorecard

| Dimension | {payload_a['target'].get('name')} | {payload_b['target'].get('name')} | Edge |
|-----------|------|------|------|
| Overall rating | ... | ... | A/B/Tie |
| Price positioning | ... | ... | A/B/Tie |
| Strongest topic | ... | ... | A/B/Tie |

Add rows for any other meaningful dimension present in the data.

---

# 🥇 Where Each Wins
- **{payload_a['target'].get('name')}**: ...
- **{payload_b['target'].get('name')}**: ...

---

# 🎯 Recommendation
One short paragraph: for a customer choosing between them, and for each owner, \
the single most important move.

END OF REPORT
"""


async def generate_comparison(
    target_a: dict,
    analysis_a: dict,
    target_b: dict,
    analysis_b: dict,
) -> dict:
    """
    Generate a head-to-head comparison report for two businesses.

    Returns dict with ``report``, ``model`` and ``provider``.
    """
    payload_a = build_payload_for_ai(
        target_a, analysis_a["zone_summary"], analysis_a["topic_gaps"],
        analysis_a["sample_reviews"], analysis_a["blue_ocean"],
    )
    payload_b = build_payload_for_ai(
        target_b, analysis_b["zone_summary"], analysis_b["topic_gaps"],
        analysis_b["sample_reviews"], analysis_b["blue_ocean"],
    )
    prompt = build_compare_prompt(payload_a, payload_b)

    try:
        result = await generate(prompt, system=COMPARE_SYSTEM_PROMPT)
        return {"report": result["text"], "model": result["model"], "provider": result["provider"]}
    except LLMError as exc:
        return {
            "report": (
                "# Comparison Unavailable\n\n"
                "The head-to-head comparison could not be generated. "
                "The individual analyses are still available below.\n\n"
                f"*Details: {exc}*"
            ),
            "model": "none",
            "provider": "none",
        }
