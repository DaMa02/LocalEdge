"""
Unit tests for the analysis module (``services.analysis``).

These tests are fully offline: they never call Google Maps or any LLM. They
exercise the deterministic pieces directly — the trilingual (EN/IT/DE) topic
classifier, the zone summary (service/dietary mix), the blue-ocean opportunity
detector, and the topic-gap computation — using synthetic ``place`` and
``review`` dicts shaped like the rest of the pipeline expects.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

# The backend package is laid out as ``backend/config`` and ``backend/services``
# (no top-level package), matching how ``services.analysis`` is imported.
_BACKEND_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(_BACKEND_DIR))

# Load ``services/analysis.py`` directly by path rather than via
# ``from services.analysis import ...``. The ``services`` package ``__init__``
# eagerly imports HTTP/LLM-backed siblings (google_places, ai_report) whose
# third-party dependencies are irrelevant here; the analysis module itself is
# pure stdlib, so we import just that file to keep these tests dependency-free.
_spec = importlib.util.spec_from_file_location(
    "analysis", _BACKEND_DIR / "services" / "analysis.py"
)
analysis = importlib.util.module_from_spec(_spec)
# Register before executing so the dataclass machinery can resolve the module's
# namespace on Python 3.9 (it looks the module up in ``sys.modules`` by name).
sys.modules[_spec.name] = analysis
_spec.loader.exec_module(analysis)

classify_topics = analysis.classify_topics
compute_zone_summary = analysis.compute_zone_summary
compute_topic_gaps = analysis.compute_topic_gaps
compute_blue_ocean_opportunities = analysis.compute_blue_ocean_opportunities
analyze_zone = analysis.analyze_zone


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _place(place_id: str, **overrides) -> dict:
    """A synthetic place with the service/dietary booleans the summary reads."""
    base = {
        "place_id": place_id,
        "rating": 4.2,
        "price_level": "PRICE_LEVEL_MODERATE",
        "user_ratings_total": 100,
        "takeout": True,
        "delivery": False,
        "dine_in": True,
        "reservable": False,
        "serves_vegetarian_food": False,
        "reviews": [],
    }
    base.update(overrides)
    return base


def _review(text: str, rating: float) -> dict:
    return {"text": text, "rating": rating}


# ---------------------------------------------------------------------------
# classify_topics — EN / IT / DE
# ---------------------------------------------------------------------------
def test_classify_topics_returns_other_for_empty_and_unrelated():
    assert classify_topics("") == ["other"]
    assert classify_topics("we came here on a Tuesday") == ["other"]


def test_classify_topics_english():
    assert "service" in classify_topics("the waiter was rude and the service was terrible")
    assert "food_quality" in classify_topics("the pizza was delicious and very fresh")
    assert "price_value" in classify_topics("nice place but way too expensive")


def test_classify_topics_italian():
    assert "service" in classify_topics("il cameriere era scortese, attesa lunga")
    assert "food_quality" in classify_topics("il cibo era buonissimo e molto fresco")
    assert "price_value" in classify_topics("buono ma troppo caro")


def test_classify_topics_german_service():
    # "kellner unhoflich, lange wartezeit" -> service
    assert "service" in classify_topics("kellner unhoflich, lange wartezeit")


def test_classify_topics_german_food_quality():
    # "essen war lecker und frisch" -> food_quality
    assert "food_quality" in classify_topics("das essen war lecker und frisch")


def test_classify_topics_german_price_value():
    # "viel zu teuer" -> price_value
    assert "price_value" in classify_topics("viel zu teuer fur das was man bekommt")


def test_classify_topics_german_ambience_and_location():
    assert "ambience" in classify_topics("sehr gemutlich und sauber, schone atmosphare")
    assert "location" in classify_topics("zentrale lage, gut erreichbar mit parkplatz")


def test_classify_topics_respects_max_topics():
    # A review touching several topics still returns at most ``max_topics``.
    text = "kellner unhoflich, essen lecker, viel zu teuer, zentrale lage"
    topics = classify_topics(text, max_topics=2)
    assert len(topics) <= 2


# ---------------------------------------------------------------------------
# compute_zone_summary — service mix + vegetarian share
# ---------------------------------------------------------------------------
def test_zone_summary_empty():
    summary = compute_zone_summary([])
    assert summary["n_places"] == 0
    assert summary["service_mix"] == {}
    assert summary["vegetarian_share"] is None


def test_zone_summary_service_mix_shares():
    # 4 places: delivery on 1/4, takeout on 3/4, dine_in on 4/4, reservable on 2/4.
    places = [
        _place("p1", delivery=True, takeout=True, dine_in=True, reservable=True,
               serves_vegetarian_food=True),
        _place("p2", delivery=False, takeout=True, dine_in=True, reservable=True,
               serves_vegetarian_food=False),
        _place("p3", delivery=False, takeout=True, dine_in=True, reservable=False,
               serves_vegetarian_food=False),
        _place("p4", delivery=False, takeout=False, dine_in=True, reservable=False,
               serves_vegetarian_food=False),
    ]
    summary = compute_zone_summary(places)

    assert summary["n_places"] == 4
    mix = summary["service_mix"]
    assert mix["delivery_share"] == pytest.approx(0.25)
    assert mix["takeout_share"] == pytest.approx(0.75)
    assert mix["dine_in_share"] == pytest.approx(1.0)
    assert mix["reservable_share"] == pytest.approx(0.5)
    # Vegetarian offered by exactly one of four places.
    assert summary["vegetarian_share"] == pytest.approx(0.25)


def test_zone_summary_ignores_missing_boolean_fields():
    # A field that is None on every place yields a None share (not 0.0).
    places = [
        _place("p1", delivery=None),
        _place("p2", delivery=None),
    ]
    summary = compute_zone_summary(places)
    assert summary["service_mix"]["delivery_share"] is None
    # Shares are computed over non-None values only: here dine_in is True on both.
    assert summary["service_mix"]["dine_in_share"] == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# compute_blue_ocean_opportunities — service opportunity
# ---------------------------------------------------------------------------
def _zone_with_delivery(share: float, n: int = 10) -> tuple:
    """Build n places with ``delivery`` True on ``round(share * n)`` of them."""
    n_true = round(share * n)
    places = []
    for i in range(n):
        places.append(_place(f"z{i}", delivery=(i < n_true)))
    summary = compute_zone_summary(places)
    return summary, places


def test_blue_ocean_strong_service_opportunity():
    # Only 10% of the zone offers delivery -> strong opportunity.
    zone_summary, _ = _zone_with_delivery(0.10)
    target = _place("target", delivery=True)

    result = compute_blue_ocean_opportunities(target, zone_summary, [])
    delivery_ops = [
        o for o in result["service_opportunities"] if o["feature"] == "delivery"
    ]
    assert len(delivery_ops) == 1
    op = delivery_ops[0]
    assert op["opportunity_strength"] == "strong"
    assert op["target_has"] is True
    assert op["zone_share"] == pytest.approx(0.10)


def test_blue_ocean_moderate_latent_opportunity():
    # 50% of the zone offers delivery -> moderate; target lacks it -> latent.
    zone_summary, _ = _zone_with_delivery(0.50)
    target = _place("target", delivery=False)

    result = compute_blue_ocean_opportunities(target, zone_summary, [])
    delivery_ops = [
        o for o in result["service_opportunities"] if o["feature"] == "delivery"
    ]
    assert len(delivery_ops) == 1
    op = delivery_ops[0]
    assert op["opportunity_strength"] == "moderate"
    assert op["target_has"] is False
    assert op["kind"] == "latent_opportunity"


def test_blue_ocean_no_opportunity_when_feature_is_common():
    # 80% of the zone offers delivery -> above the moderate cutoff -> no op.
    zone_summary, _ = _zone_with_delivery(0.80)
    target = _place("target", delivery=True)

    result = compute_blue_ocean_opportunities(target, zone_summary, [])
    delivery_ops = [
        o for o in result["service_opportunities"] if o["feature"] == "delivery"
    ]
    assert delivery_ops == []


# ---------------------------------------------------------------------------
# compute_topic_gaps
# ---------------------------------------------------------------------------
def test_topic_gaps_positive_gap_for_strong_target():
    # Target praises food (high ratings); zone is lukewarm on food.
    target_reviews = [
        _review("essen war lecker und frisch", 5),
        _review("the pizza was delicious and very fresh", 5),
        _review("cibo buonissimo e molto fresco", 4),
    ]
    zone_reviews = [
        _review("food was bland and stale", 2),
        _review("cibo insipido", 2),
    ]

    gaps = compute_topic_gaps(target_reviews, zone_reviews)
    by_topic = {g["topic"]: g for g in gaps}

    # Every TOPICS entry is represented in the output.
    assert set(by_topic) == {
        "food_quality", "service", "ambience", "price_value", "location", "other",
    }

    food = by_topic["food_quality"]
    assert food["n_reviews_topic"] == 3
    # compute_topic_gaps rounds averages to 2 decimals (like its sibling fields).
    assert food["avg_rating_topic"] == pytest.approx(round((5 + 5 + 4) / 3, 2))
    # Target clearly outscores the zone on food quality.
    assert food["gap_vs_zone"] > 0


def test_topic_gaps_confidence_is_low_for_few_reviews():
    target_reviews = [_review("kellner unhoflich, lange wartezeit", 2)]
    zone_reviews = [_review("guter service, freundliches personal", 5)]

    gaps = compute_topic_gaps(target_reviews, zone_reviews)
    service = next(g for g in gaps if g["topic"] == "service")

    assert service["n_reviews_topic"] == 1
    # Fewer than 5 topic reviews -> low confidence.
    assert service["topic_confidence"] == "low"
    # Target underperforms the zone on service -> negative gap.
    assert service["gap_vs_zone"] < 0


# ---------------------------------------------------------------------------
# compute_blue_ocean_opportunities — price positioning, topic strengths, dietary
# ---------------------------------------------------------------------------
def test_blue_ocean_price_topic_and_dietary():
    # Target is cheaper than the zone and offers vegetarian food in a zone where
    # few do; it also clearly outperforms on food quality.
    target = _place(
        "target",
        price_level="PRICE_LEVEL_INEXPENSIVE",  # numeric 1
        serves_vegetarian_food=True,
    )
    zone_summary = {
        "avg_price_numeric": 2.5,          # target (1) is cheaper than the zone
        "service_mix": {},                 # no service signal here
        "vegetarian_share": 0.10,          # < 0.30 -> strong dietary opportunity
    }
    topic_gaps = [
        {"topic": "food_quality", "gap_vs_zone": 0.5, "n_reviews_topic": 12,
         "topic_confidence": "medium"},
        {"topic": "service", "gap_vs_zone": 0.1, "n_reviews_topic": 8,
         "topic_confidence": "medium"},  # gap <= 0.2 -> not a strength
    ]

    result = compute_blue_ocean_opportunities(target, zone_summary, topic_gaps)

    assert result["price_positioning"]["position"] == "cheaper_than_zone"

    strengths = {s["topic"] for s in result["topic_strengths"]}
    assert "food_quality" in strengths      # gap 0.5 over 12 reviews qualifies
    assert "service" not in strengths       # gap 0.1 is below the 0.2 threshold

    veg = [d for d in result["dietary_opportunities"] if d["feature"] == "vegetarian"]
    assert len(veg) == 1
    assert veg[0]["target_has"] is True
    assert veg[0]["opportunity_strength"] == "strong"


# ---------------------------------------------------------------------------
# analyze_zone — the orchestrator (async, no network)
# ---------------------------------------------------------------------------
async def test_analyze_zone_excludes_target_from_zone():
    """The zone baseline must be competitors-only (target excluded)."""
    target = _place("T", rating=4.9, reviews=[_review("essen war lecker und frisch", 5)])
    comp1 = _place("C1", rating=4.0, reviews=[_review("food was bland", 2)])
    comp2 = _place("C2", rating=4.0, reviews=[_review("cibo insipido", 2)])

    # main.py passes [competitors... , target]; analyze_zone must drop the target.
    result = await analyze_zone(target, [comp1, comp2, target])

    # Zone summary counts competitors only (target excluded).
    assert result["zone_summary"]["n_places"] == 2
    assert result["zone_summary"]["avg_rating"] == pytest.approx(4.0)  # 4.9 excluded

    # Sample reviews come from the target.
    assert result["sample_reviews"] == target["reviews"]

    # Target outperforms the (competitor-only) zone on food quality.
    food = next(g for g in result["topic_gaps"] if g["topic"] == "food_quality")
    assert food["gap_vs_zone"] > 0
