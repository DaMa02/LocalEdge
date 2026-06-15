# services/analysis.py
"""
Enhanced topic analysis and zone summary for LocalEdge.

Implements:
- Bilingual (EN/IT) weighted topic classifier with phrase matching
- Negation handling for improved accuracy
- Topic confidence levels based on review count
- Zone summary with service/dietary mix analysis
- Topic gaps calculation
- Blue ocean opportunity detection with tiered strength
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

# -----------------------------
# Topics
# -----------------------------
TOPICS = ["food_quality", "service", "ambience", "price_value", "location", "other"]

# -----------------------------
# Text normalization
# -----------------------------
_WORD_RE = re.compile(r"[a-z0-9']+", re.IGNORECASE)


def _normalize_text(text: str) -> str:
    """
    Lowercase + remove diacritics + normalize whitespace.
    Keeps ASCII letters/digits and apostrophes to support contractions.
    """
    if not text:
        return ""
    t = text.strip().lower()
    t = unicodedata.normalize("NFKD", t)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"\s+", " ", t)
    return t


def _tokenize(text: str) -> List[str]:
    return _WORD_RE.findall(text or "")


# -----------------------------
# Weighted bilingual lexicon
# -----------------------------
@dataclass(frozen=True)
class TopicLexicon:
    words: Dict[str, float]
    phrases: Dict[str, float]


LEXICON: Dict[str, TopicLexicon] = {
    "service": TopicLexicon(
        words={
            # EN
            "staff": 1.2, "waiter": 1.4, "waitress": 1.4, "server": 1.2,
            "service": 1.0, "manager": 1.0, "host": 1.0, "friendly": 0.8,
            "rude": 1.6, "polite": 0.8, "slow": 1.3, "fast": 0.9,
            "queue": 0.8, "waiting": 0.8, "wait": 0.8, "reservation": 0.8,
            "booked": 0.6, "attentive": 1.2, "helpful": 1.0, "professional": 1.0,
            # IT
            "personale": 1.2, "cameriere": 1.4, "camerieri": 1.4,
            "servizio": 1.0, "gestore": 1.0, "direttore": 1.0,
            "cordiale": 0.8, "scortese": 1.6, "gentile": 0.8,
            "lento": 1.3, "veloce": 0.9, "coda": 0.8, "attesa": 0.8,
            "prenotazione": 0.8, "prenotazioni": 0.8,
            # DE ("service" already covered by the EN entry above)
            "bedienung": 1.2, "kellner": 1.4, "kellnerin": 1.4,
            "personal": 1.2, "freundlich": 0.8, "unhoflich": 1.6,
            "langsam": 1.3, "schnell": 0.9,
            "wartezeit": 1.2, "warten": 0.8, "reservierung": 0.8,
            "aufmerksam": 1.2, "hilfsbereit": 1.0, "zuvorkommend": 1.0,
        },
        phrases={
            # EN
            "long wait": 1.4, "waiting time": 1.2, "took forever": 1.6,
            "great service": 1.2, "terrible service": 1.8, "friendly staff": 1.2,
            "rude staff": 1.8, "poor service": 1.6, "excellent service": 1.4,
            # IT
            "servizio pessimo": 1.8, "servizio ottimo": 1.2,
            "personale gentile": 1.2, "personale scortese": 1.8,
            "attesa lunga": 1.4, "tempi di attesa": 1.2,
            # DE
            "lange wartezeit": 1.4, "schlechter service": 1.6,
            "guter service": 1.2, "freundliches personal": 1.2,
            "unfreundliches personal": 1.8,
        },
    ),
    "food_quality": TopicLexicon(
        words={
            # EN
            "food": 0.9, "pizza": 1.2, "pasta": 1.1, "sushi": 1.1,
            "burger": 1.0, "dish": 0.9, "ingredients": 1.0, "fresh": 1.2,
            "stale": 1.4, "delicious": 1.3, "tasty": 1.1, "bland": 1.4,
            "overcooked": 1.4, "undercooked": 1.4, "burnt": 1.4, "raw": 1.4,
            "flavor": 1.1, "flavour": 1.1, "authentic": 1.2, "homemade": 1.2,
            "portion": 1.0, "portions": 1.0, "crispy": 1.1, "tender": 1.1,
            # IT
            "cibo": 0.9, "piatto": 0.9, "piatti": 0.9, "ingredienti": 1.0,
            "fresco": 1.2, "freschi": 1.2, "stantio": 1.4, "buonissimo": 1.3,
            "delizioso": 1.3, "gustoso": 1.1, "insipido": 1.4,
            "stracotto": 1.4, "crudo": 1.4, "bruciato": 1.4,
            # DE ("pizza" and "portion" already covered by the EN entries above)
            "essen": 0.9, "gericht": 0.9, "lecker": 1.3, "frisch": 1.2,
            "kostlich": 1.3, "geschmack": 1.1,
            "portionen": 1.0, "fad": 1.4, "zah": 1.4, "verbrannt": 1.4,
            "hausgemacht": 1.2, "knusprig": 1.1,
        },
        phrases={
            # EN
            "high quality ingredients": 1.4, "best pizza": 1.2,
            "food was amazing": 1.3, "food was awful": 1.8,
            "very fresh": 1.2, "not fresh": 1.6,
            # IT
            "ingredienti di qualita": 1.4, "pizza buonissima": 1.2,
            "cibo buonissimo": 1.3, "cibo pessimo": 1.8,
            "molto fresco": 1.2, "non fresco": 1.6,
            # DE
            "sehr lecker": 1.3, "frisch und lecker": 1.4,
            "das essen war lecker": 1.3, "kleine portionen": 1.4,
            "nicht frisch": 1.6,
        },
    ),
    "ambience": TopicLexicon(
        words={
            # EN
            "ambience": 1.0, "atmosphere": 1.0, "cozy": 1.1, "clean": 0.9,
            "dirty": 1.5, "noise": 1.0, "noisy": 1.2, "loud": 1.1,
            "music": 0.7, "decor": 0.8, "comfortable": 0.9, "vibe": 1.0,
            "view": 0.9, "terrace": 1.0, "outdoor": 0.9, "romantic": 1.1,
            # IT
            "atmosfera": 1.0, "ambiente": 0.9, "accogliente": 1.1,
            "pulito": 0.9, "sporco": 1.5, "rumore": 1.0, "rumoroso": 1.2,
            "chiassoso": 1.1, "musica": 0.7, "arredo": 0.8, "comodo": 0.9,
            "vista": 0.9, "terrazza": 1.0,
            # DE
            "atmosphare": 1.0, "gemutlich": 1.1,
            "sauber": 0.9, "schmutzig": 1.5, "laut": 1.1, "ruhig": 1.0,
            "larm": 1.0, "musik": 0.7, "einrichtung": 0.8, "aussicht": 0.9,
            "terrasse": 1.0,
        },
        phrases={
            # EN
            "nice atmosphere": 1.1, "too noisy": 1.3, "very loud": 1.2,
            "super clean": 1.1, "dirty tables": 1.6, "great vibe": 1.2,
            # IT
            "bella atmosfera": 1.1, "troppo rumoroso": 1.3,
            "molto chiassoso": 1.2, "molto pulito": 1.1, "tavoli sporchi": 1.6,
            # DE
            "schone atmosphare": 1.1, "sehr gemutlich": 1.2,
            "zu laut": 1.3, "sehr sauber": 1.1, "schmutzige tische": 1.6,
        },
    ),
    "price_value": TopicLexicon(
        words={
            # EN
            "price": 1.0, "prices": 1.0, "expensive": 1.4, "overpriced": 1.6,
            "cheap": 1.0, "affordable": 1.0, "value": 1.0, "worth": 0.9,
            "bill": 1.0, "cost": 1.0, "budget": 1.0, "pricey": 1.3,
            # IT
            "prezzo": 1.0, "prezzi": 1.0, "caro": 1.4, "costoso": 1.4,
            "sovrapprezzo": 1.3, "economico": 1.0, "conveniente": 1.0,
            "valore": 1.0, "conto": 1.0, "costo": 1.0,
            # DE
            "preis": 1.0, "preise": 1.0, "teuer": 1.4, "uberteuert": 1.6,
            "gunstig": 1.0, "preiswert": 1.0, "wert": 0.9, "rechnung": 1.0,
            "kosten": 1.0, "lohnt": 0.9,
        },
        phrases={
            # EN
            "good value": 1.3, "value for money": 1.5, "not worth": 1.5,
            "too expensive": 1.6, "great value": 1.4, "rip off": 1.8,
            # IT
            "ottimo rapporto qualita prezzo": 1.8, "rapporto qualita prezzo": 1.5,
            "non vale": 1.5, "troppo caro": 1.6,
            # DE
            "preis-leistung": 1.5, "gutes preis-leistungs-verhaltnis": 1.8,
            "viel zu teuer": 1.6, "lohnt sich nicht": 1.5, "lohnt sich": 1.3,
        },
    ),
    "location": TopicLexicon(
        words={
            # EN
            "location": 1.1, "central": 1.0, "near": 0.7, "close": 0.7,
            "walk": 0.6, "view": 0.8, "parking": 0.9, "accessible": 1.0,
            # IT
            "posizione": 1.1, "centrale": 1.0, "vicino": 0.7, "vicina": 0.7,
            "raggiungibile": 0.7, "vista": 0.8, "parcheggio": 0.9,
            # DE
            "lage": 1.1, "zentral": 1.0, "parkplatz": 0.9, "erreichbar": 0.7,
            "nahe": 0.7, "innenstadt": 0.9,
        },
        phrases={
            # EN
            "great location": 1.3, "close to": 0.8, "near the": 0.8,
            "easy to reach": 1.0, "hard to find": 1.2, "no parking": 1.3,
            # IT
            "ottima posizione": 1.3, "vicino a": 0.8,
            "facile da raggiungere": 1.0,
            # DE
            "zentrale lage": 1.3, "gut erreichbar": 1.0,
            "keine parkplatze": 1.3,
        },
    ),
}

_NEGATIONS = {
    # EN
    "not", "no", "never", "without",
    # IT
    "non", "mai", "nessun", "nessuna", "senza",
    # DE
    "nicht", "kein", "keine", "nie", "ohne",
}


def _score_topic(text_norm: str, tokens: List[str], topic: str) -> float:
    """Score a topic based on word and phrase matches."""
    lex = LEXICON.get(topic)
    if not lex:
        return 0.0
    
    score = 0.0

    # Phrase matching
    for phrase, w in lex.phrases.items():
        if phrase in text_norm:
            score += w

    # Word matching
    token_set = set(tokens)
    for word, w in lex.words.items():
        if word in token_set:
            score += w

    # Negation bump - if negation found near topic words, increase relevance
    if topic in {"price_value", "service", "food_quality", "ambience"}:
        for i, tok in enumerate(tokens):
            if tok in _NEGATIONS:
                window = tokens[i + 1 : i + 4]
                for wtok in window:
                    if wtok in lex.words:
                        score += 0.4
                        break

    return score


def classify_topics(text: str, threshold: float = 1.2, max_topics: int = 2) -> List[str]:
    """
    Bilingual weighted lexicon classifier.
    Returns up to `max_topics` topics whose score >= threshold, else ["other"].
    """
    if not text:
        return ["other"]

    text_norm = _normalize_text(text)
    tokens = _tokenize(text_norm)

    scores: List[Tuple[str, float]] = []
    for t in ("food_quality", "service", "ambience", "price_value", "location"):
        scores.append((t, _score_topic(text_norm, tokens, t)))

    scores.sort(key=lambda x: x[1], reverse=True)
    picked = [t for t, s in scores if s >= threshold][:max_topics]
    return picked if picked else ["other"]


# -----------------------------
# Confidence levels
# -----------------------------
def _topic_confidence(n: Optional[int]) -> str:
    """
    Confidence from number of topic-tagged reviews for that place/topic.
    """
    if n is None:
        return "low"
    try:
        n = int(n)
    except Exception:
        return "low"
    if n >= 15:
        return "high"
    if n >= 5:
        return "medium"
    return "low"


# -----------------------------
# Price level mapping
# -----------------------------
def _map_price_level_to_numeric(price_level_str: Optional[str]) -> Tuple[Optional[int], Optional[str]]:
    mapping = {
        "PRICE_LEVEL_FREE": (0, "free"),
        "PRICE_LEVEL_INEXPENSIVE": (1, "inexpensive"),
        "PRICE_LEVEL_MODERATE": (2, "moderate"),
        "PRICE_LEVEL_EXPENSIVE": (3, "expensive"),
        "PRICE_LEVEL_VERY_EXPENSIVE": (4, "very_expensive"),
    }
    return mapping.get(price_level_str, (None, None))


# -----------------------------
# Zone summary
# -----------------------------
def compute_zone_summary(places: List[dict]) -> dict:
    """Compute summary statistics for a zone including service mix."""
    if not places:
        return {
            "avg_rating": 0,
            "avg_price_numeric": 0,
            "n_places": 0,
            "total_reviews": 0,
            "service_mix": {},
            "vegetarian_share": None,
        }

    # Rating average
    ratings = [p.get("rating", 0) for p in places if p.get("rating")]
    avg_rating = sum(ratings) / len(ratings) if ratings else 0

    # Price average
    price_numeric = []
    for p in places:
        num, _ = _map_price_level_to_numeric(p.get("price_level"))
        if num is not None:
            price_numeric.append(num)
    avg_price = sum(price_numeric) / len(price_numeric) if price_numeric else 0

    total_reviews = sum(p.get("user_ratings_total", 0) for p in places)

    # Service mix analysis
    def _bool_share(col_name: str) -> Optional[float]:
        vals = [p.get(col_name) for p in places if p.get(col_name) is not None]
        if not vals:
            return None
        return sum(1 for v in vals if v is True) / len(vals)

    service_mix = {
        "takeout_share": _bool_share("takeout"),
        "delivery_share": _bool_share("delivery"),
        "dine_in_share": _bool_share("dine_in"),
        "reservable_share": _bool_share("reservable"),
    }

    veg_share = _bool_share("serves_vegetarian_food")

    return {
        "avg_rating": round(avg_rating, 2),
        "avg_price_numeric": round(avg_price, 2),
        "n_places": len(places),
        "total_reviews": total_reviews,
        "service_mix": service_mix,
        "vegetarian_share": veg_share,
    }


# -----------------------------
# Topic gaps
# -----------------------------
def compute_topic_gaps(
    target_reviews: List[dict],
    zone_reviews: List[dict],
) -> List[dict]:
    """
    Compute topic gaps between target place and zone average.
    Includes confidence levels.
    """
    # Classify and aggregate target reviews
    target_by_topic = defaultdict(list)
    for review in target_reviews:
        topics = classify_topics(review.get("text", ""))
        rating = review.get("rating", 0)
        for topic in topics:
            target_by_topic[topic].append(rating)

    # Classify and aggregate zone reviews
    zone_by_topic = defaultdict(list)
    for review in zone_reviews:
        topics = classify_topics(review.get("text", ""))
        rating = review.get("rating", 0)
        for topic in topics:
            zone_by_topic[topic].append(rating)

    # Compute gaps for each topic
    gaps = []
    for topic in TOPICS:
        target_ratings = target_by_topic.get(topic, [])
        zone_ratings = zone_by_topic.get(topic, [])

        target_avg = sum(target_ratings) / len(target_ratings) if target_ratings else 0
        zone_avg = sum(zone_ratings) / len(zone_ratings) if zone_ratings else 0

        gap = target_avg - zone_avg if target_ratings else 0
        n_reviews = len(target_ratings)
        confidence = _topic_confidence(n_reviews)

        gaps.append({
            "topic": topic,
            "avg_rating_topic": round(target_avg, 2),
            "zone_avg_rating_topic": round(zone_avg, 2),
            "gap_vs_zone": round(gap, 2),
            "n_reviews_topic": n_reviews,
            "zone_n_reviews_topic": len(zone_ratings),
            "topic_confidence": confidence,
        })

    # Sort by gap (descending)
    gaps.sort(key=lambda x: x["gap_vs_zone"], reverse=True)
    return gaps


# -----------------------------
# Blue ocean opportunities
# -----------------------------
def _opportunity_strength(zone_share: float) -> Optional[str]:
    """Tiered opportunity strength based on zone share."""
    if zone_share < 0.30:
        return "strong"
    if zone_share < 0.60:
        return "moderate"
    return None


def compute_blue_ocean_opportunities(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: List[dict],
) -> dict:
    """Detect blue ocean opportunities with tiered strength levels."""
    
    # PRICE POSITIONING
    target_price_num, target_price_label = _map_price_level_to_numeric(target_place.get("price_level"))
    zone_price_num = zone_summary.get("avg_price_numeric")

    price_positioning = None
    if target_price_num is not None and zone_price_num is not None:
        if target_price_num < zone_price_num - 0.5:
            pos = "cheaper_than_zone"
        elif target_price_num > zone_price_num + 0.5:
            pos = "more_expensive_than_zone"
        else:
            pos = "aligned_with_zone"
        price_positioning = {
            "target_price_level": target_price_label,
            "zone_avg_price_level_numeric": zone_price_num,
            "position": pos,
        }

    # SERVICE OPPORTUNITIES (tiered)
    service_mix = zone_summary.get("service_mix") or {}
    service_opportunities: List[dict] = []

    def _eval_service(feature_name: str, human_label: str) -> None:
        zone_share = service_mix.get(f"{feature_name}_share")
        if zone_share is None:
            return

        strength = _opportunity_strength(float(zone_share))
        if not strength:
            return

        target_has = bool(target_place.get(feature_name))
        if target_has:
            service_opportunities.append({
                "feature": feature_name,
                "label": human_label,
                "zone_share": float(zone_share),
                "target_has": True,
                "kind": "differentiator" if strength == "strong" else "advantage",
                "opportunity_strength": strength,
                "explanation": (
                    f"{human_label} is offered by only {float(zone_share):.0%} of nearby places; "
                    f"the target place offers it."
                ),
            })
        else:
            service_opportunities.append({
                "feature": feature_name,
                "label": human_label,
                "zone_share": float(zone_share),
                "target_has": False,
                "kind": "latent_opportunity",
                "opportunity_strength": strength,
                "explanation": (
                    f"{human_label} is offered by only {float(zone_share):.0%} of nearby places; "
                    f"this could be a differentiator."
                ),
            })

    _eval_service("delivery", "Delivery")
    _eval_service("takeout", "Takeout")
    _eval_service("dine_in", "Dine-in")
    _eval_service("reservable", "Table Reservations")

    # DIETARY OPPORTUNITIES (tiered)
    veg_share = zone_summary.get("vegetarian_share")
    dietary_opportunities: List[dict] = []

    if veg_share is not None:
        strength = _opportunity_strength(float(veg_share))
        if strength:
            target_veg = bool(target_place.get("serves_vegetarian_food"))
            if target_veg:
                dietary_opportunities.append({
                    "feature": "vegetarian",
                    "zone_share": float(veg_share),
                    "target_has": True,
                    "kind": "differentiator" if strength == "strong" else "advantage",
                    "opportunity_strength": strength,
                    "explanation": (
                        f"Vegetarian options are offered by only {float(veg_share):.0%} of nearby places; "
                        f"the target place offers them."
                    ),
                })
            else:
                dietary_opportunities.append({
                    "feature": "vegetarian",
                    "zone_share": float(veg_share),
                    "target_has": False,
                    "kind": "latent_opportunity",
                    "opportunity_strength": strength,
                    "explanation": (
                        f"Vegetarian options are offered by only {float(veg_share):.0%} of nearby places; "
                        f"adding them could be a differentiator."
                    ),
                })

    # TOPIC STRENGTHS (include confidence)
    topic_strengths: List[dict] = []
    for row in topic_gaps:
        topic = row.get("topic")
        gap = row.get("gap_vs_zone")
        n_reviews = row.get("n_reviews_topic")
        conf = row.get("topic_confidence") or _topic_confidence(n_reviews)

        if topic and gap is not None and n_reviews is not None:
            if int(n_reviews) >= 3 and float(gap) > 0.2:
                topic_strengths.append({
                    "topic": topic,
                    "gap_vs_zone": float(gap),
                    "n_reviews_topic": int(n_reviews),
                    "topic_confidence": conf,
                    "explanation": (
                        f"The place is above the zone average on '{topic}' "
                        f"with a gap of ~{float(gap):.2f} over {int(n_reviews)} reviews "
                        f"(confidence: {conf})."
                    ),
                })

    return {
        "price_positioning": price_positioning,
        "service_opportunities": service_opportunities,
        "dietary_opportunities": dietary_opportunities,
        "topic_strengths": topic_strengths,
    }


# -----------------------------
# Main analysis function
# -----------------------------
async def analyze_zone(
    target_place: dict,
    zone_places: List[dict]
) -> dict:
    """
    Perform complete zone analysis for a target place.

    Args:
        target_place: Target place with reviews
        zone_places: All competitor places with reviews

    Returns:
        Complete analysis result
    """
    # Competitors = zone minus the target itself. Using a single competitors-only
    # baseline keeps the zone summary, topic gaps and blue-ocean shares consistent
    # (previously the summary included the target, biasing avg/shares vs itself).
    competitors = [p for p in zone_places if p["place_id"] != target_place["place_id"]]

    # Compute zone summary over competitors only
    zone_summary = compute_zone_summary(competitors)

    # Gather all competitor reviews
    zone_reviews = []
    for place in competitors:
        zone_reviews.extend(place.get("reviews", []))

    target_reviews = target_place.get("reviews", [])

    # Compute topic gaps
    topic_gaps = compute_topic_gaps(target_reviews, zone_reviews)

    # Detect blue ocean opportunities
    blue_ocean = compute_blue_ocean_opportunities(
        target_place, zone_summary, topic_gaps
    )

    # Sample reviews (up to 10)
    sample_reviews = target_reviews[:10] if target_reviews else []

    return {
        "zone_summary": zone_summary,
        "topic_gaps": topic_gaps,
        "sample_reviews": sample_reviews,
        "blue_ocean": blue_ocean
    }
