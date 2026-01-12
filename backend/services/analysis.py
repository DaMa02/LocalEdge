"""
Topic analysis and zone summary for LocalEdge.

Implements:
- Bilingual (EN/IT) weighted topic classifier
- Zone summary computation
- Topic gaps calculation
- Blue ocean opportunity detection
"""

from typing import Optional
from collections import defaultdict


# Topics for classification
TOPICS = ["food_quality", "service", "ambience", "price_value", "location", "other"]

# Bilingual weighted lexicon for topic classification
# Each word has a weight indicating its strength as an indicator
TOPIC_LEXICON = {
    "food_quality": {
        # English
        "food": 1.0, "taste": 1.2, "tasty": 1.2, "delicious": 1.5, "fresh": 1.3,
        "flavor": 1.2, "flavour": 1.2, "cooked": 1.0, "dish": 0.8, "dishes": 0.8,
        "meal": 0.9, "menu": 0.7, "ingredient": 1.1, "ingredients": 1.1,
        "quality": 1.0, "portion": 1.0, "portions": 1.0, "authentic": 1.3,
        "bland": 1.2, "overcooked": 1.3, "undercooked": 1.3, "stale": 1.3,
        "soggy": 1.2, "crispy": 1.1, "tender": 1.2, "juicy": 1.2,
        "pizza": 0.9, "pasta": 0.9, "steak": 0.9, "fish": 0.8, "seafood": 0.9,
        "sushi": 0.9, "burger": 0.8, "salad": 0.7, "dessert": 0.8,
        # Italian
        "cibo": 1.0, "gusto": 1.2, "gustoso": 1.2, "delizioso": 1.5, "fresco": 1.3,
        "sapore": 1.2, "cucinato": 1.0, "piatto": 0.8, "piatti": 0.8,
        "pasto": 0.9, "qualità": 1.0, "porzione": 1.0, "porzioni": 1.0,
        "autentico": 1.3, "insipido": 1.2, "scotto": 1.3, "crudo": 1.0,
        "croccante": 1.1, "tenero": 1.2, "succoso": 1.2,
    },
    "service": {
        # English
        "service": 1.5, "waiter": 1.3, "waitress": 1.3, "staff": 1.3, "server": 1.3,
        "friendly": 1.2, "rude": 1.5, "attentive": 1.3, "slow": 1.1, "fast": 1.0,
        "quick": 1.0, "wait": 0.9, "waiting": 0.9, "waited": 0.9,
        "polite": 1.2, "impolite": 1.3, "helpful": 1.2, "professional": 1.2,
        "reservation": 1.0, "table": 0.7, "seated": 0.8, "greeting": 1.0,
        "ignored": 1.4, "attentivo": 1.3, "welcoming": 1.2, "hospitable": 1.3,
        # Italian
        "servizio": 1.5, "cameriere": 1.3, "cameriera": 1.3, "personale": 1.3,
        "cortese": 1.2, "scortese": 1.5, "lento": 1.1, "veloce": 1.0,
        "attesa": 0.9, "educato": 1.2, "professionale": 1.2,
        "prenotazione": 1.0, "tavolo": 0.7, "accogliente": 1.2,
    },
    "ambience": {
        # English
        "atmosphere": 1.5, "ambiance": 1.5, "ambience": 1.5, "vibe": 1.3, "vibes": 1.3,
        "cozy": 1.3, "cosy": 1.3, "romantic": 1.2, "noisy": 1.2, "loud": 1.1,
        "quiet": 1.1, "crowded": 1.0, "spacious": 1.1, "clean": 1.0, "dirty": 1.3,
        "decor": 1.2, "decoration": 1.2, "interior": 1.1, "lighting": 1.1,
        "music": 0.9, "view": 1.0, "terrace": 1.0, "outdoor": 0.9, "patio": 1.0,
        "beautiful": 0.8, "ugly": 1.0, "modern": 0.9, "traditional": 0.9,
        # Italian
        "atmosfera": 1.5, "ambiente": 1.5, "accogliente": 1.3, "romantico": 1.2,
        "rumoroso": 1.2, "silenzioso": 1.1, "affollato": 1.0, "spazioso": 1.1,
        "pulito": 1.0, "sporco": 1.3, "arredamento": 1.2, "illuminazione": 1.1,
        "musica": 0.9, "vista": 1.0, "terrazza": 1.0, "esterno": 0.9,
        "bello": 0.8, "moderno": 0.9, "tradizionale": 0.9,
    },
    "price_value": {
        # English
        "price": 1.5, "prices": 1.5, "expensive": 1.4, "cheap": 1.3, "affordable": 1.3,
        "value": 1.3, "worth": 1.2, "overpriced": 1.5, "underpriced": 1.3,
        "money": 1.1, "cost": 1.1, "budget": 1.2, "reasonable": 1.2,
        "pricey": 1.4, "bargain": 1.3, "deal": 1.0, "tip": 0.8, "bill": 0.9,
        # Italian
        "prezzo": 1.5, "prezzi": 1.5, "costoso": 1.4, "economico": 1.3, "conveniente": 1.3,
        "valore": 1.3, "caro": 1.4, "soldi": 1.1, "costo": 1.1,
        "ragionevole": 1.2, "affare": 1.3, "conto": 0.9,
    },
    "location": {
        # English
        "location": 1.5, "located": 1.3, "area": 1.0, "neighborhood": 1.2,
        "neighbourhood": 1.2, "parking": 1.3, "park": 0.8, "walk": 0.8,
        "walking": 0.8, "distance": 1.0, "nearby": 0.9, "central": 1.1,
        "accessible": 1.2, "convenient": 1.1, "find": 0.7, "hidden": 1.0,
        "street": 0.7, "corner": 0.8, "downtown": 1.0, "center": 0.9, "centre": 0.9,
        # Italian
        "posizione": 1.5, "zona": 1.0, "quartiere": 1.2, "parcheggio": 1.3,
        "camminata": 0.8, "distanza": 1.0, "vicino": 0.9, "centrale": 1.1,
        "accessibile": 1.2, "comodo": 1.1, "strada": 0.7, "centro": 0.9,
    }
}


class TopicClassifier:
    """
    Bilingual weighted topic classifier for review text.
    
    Uses phrase + token scoring with multi-label classification.
    Maximum 2 topics per review, with thresholding.
    """
    
    def __init__(self, min_score: float = 0.5, max_topics: int = 2):
        """
        Initialize the classifier.
        
        Args:
            min_score: Minimum score threshold for topic assignment
            max_topics: Maximum number of topics to assign per review
        """
        self.min_score = min_score
        self.max_topics = max_topics
        self.lexicon = TOPIC_LEXICON
    
    def classify(self, text: str) -> list[str]:
        """
        Classify a review text into topics.
        
        Args:
            text: Review text to classify
            
        Returns:
            List of topic names (max 2)
        """
        if not text:
            return ["other"]
        
        # Normalize text
        text_lower = text.lower()
        words = text_lower.split()
        
        # Calculate scores for each topic
        scores = {}
        for topic, lexicon in self.lexicon.items():
            score = 0.0
            for word, weight in lexicon.items():
                # Count occurrences and weight by frequency
                count = words.count(word)
                if count > 0:
                    # Diminishing returns for repeated words
                    score += weight * (1 + 0.5 * (count - 1))
            scores[topic] = score
        
        # Sort by score and filter by threshold
        sorted_topics = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        filtered = [(t, s) for t, s in sorted_topics if s >= self.min_score]
        
        if not filtered:
            return ["other"]
        
        # Return top N topics
        return [t for t, s in filtered[:self.max_topics]]


def compute_zone_summary(places: list[dict]) -> dict:
    """
    Compute summary statistics for a zone.
    
    Args:
        places: List of place dictionaries with ratings, reviews, etc.
        
    Returns:
        Zone summary dictionary
    """
    if not places:
        return {
            "avg_rating": 0,
            "avg_price_numeric": 0,
            "n_places": 0,
            "total_reviews": 0
        }
    
    # Calculate averages
    ratings = [p.get("rating", 0) for p in places if p.get("rating")]
    avg_rating = sum(ratings) / len(ratings) if ratings else 0
    
    # Convert price levels to numeric
    price_map = {
        "PRICE_LEVEL_FREE": 0,
        "PRICE_LEVEL_INEXPENSIVE": 1,
        "PRICE_LEVEL_MODERATE": 2,
        "PRICE_LEVEL_EXPENSIVE": 3,
        "PRICE_LEVEL_VERY_EXPENSIVE": 4,
    }
    
    prices = []
    for p in places:
        price_level = p.get("price_level", "")
        if price_level in price_map:
            prices.append(price_map[price_level])
    
    avg_price = sum(prices) / len(prices) if prices else 0
    
    total_reviews = sum(p.get("user_ratings_total", 0) for p in places)
    
    return {
        "avg_rating": round(avg_rating, 2),
        "avg_price_numeric": round(avg_price, 2),
        "n_places": len(places),
        "total_reviews": total_reviews
    }


def compute_topic_gaps(
    target_reviews: list[dict],
    zone_reviews: list[dict],
    classifier: TopicClassifier
) -> list[dict]:
    """
    Compute topic gaps between target place and zone average.
    
    Args:
        target_reviews: Reviews for the target place
        zone_reviews: All reviews in the zone (competitors)
        classifier: Topic classifier instance
        
    Returns:
        List of topic gap dictionaries
    """
    # Classify and aggregate target reviews
    target_by_topic = defaultdict(list)
    for review in target_reviews:
        topics = classifier.classify(review.get("text", ""))
        rating = review.get("rating", 0)
        for topic in topics:
            target_by_topic[topic].append(rating)
    
    # Classify and aggregate zone reviews
    zone_by_topic = defaultdict(list)
    for review in zone_reviews:
        topics = classifier.classify(review.get("text", ""))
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
        
        gaps.append({
            "topic": topic,
            "avg_rating_topic": round(target_avg, 2),
            "gap_vs_zone": round(gap, 2),
            "n_reviews_topic": len(target_ratings)
        })
    
    # Sort by gap (descending)
    gaps.sort(key=lambda x: x["gap_vs_zone"], reverse=True)
    
    return gaps


def detect_blue_ocean(
    target_place: dict,
    zone_summary: dict,
    topic_gaps: list[dict],
    zone_places: list[dict]
) -> dict:
    """
    Detect blue ocean opportunities for the target place.
    
    Args:
        target_place: Target place details
        zone_summary: Zone summary statistics
        topic_gaps: Topic gap analysis
        zone_places: All places in the zone
        
    Returns:
        Blue ocean opportunities dictionary
    """
    opportunities = {
        "price_positioning": None,
        "service_opportunities": [],
        "dietary_opportunities": [],
        "topic_strengths": []
    }
    
    # Price positioning analysis
    price_map = {
        "PRICE_LEVEL_FREE": 0,
        "PRICE_LEVEL_INEXPENSIVE": 1,
        "PRICE_LEVEL_MODERATE": 2,
        "PRICE_LEVEL_EXPENSIVE": 3,
        "PRICE_LEVEL_VERY_EXPENSIVE": 4,
    }
    
    target_price = price_map.get(target_place.get("price_level", ""), None)
    zone_avg_price = zone_summary.get("avg_price_numeric", 0)
    
    if target_price is not None:
        if target_price < zone_avg_price - 0.5:
            position = "budget_leader"
        elif target_price > zone_avg_price + 0.5:
            position = "premium_positioned"
        else:
            position = "competitive"
        
        opportunities["price_positioning"] = {
            "position": position,
            "target_price_level": target_price,
            "zone_avg_price_level_numeric": zone_avg_price
        }
    
    # Service opportunities (based on zone review content)
    # Check if services are underrepresented in zone
    service_keywords = {
        "delivery": "Delivery Service",
        "takeout": "Takeout",
        "takeaway": "Takeaway",
        "outdoor": "Outdoor Seating",
        "terrace": "Terrace Dining",
        "private": "Private Events",
        "catering": "Catering",
        "breakfast": "Breakfast Service",
        "brunch": "Brunch Service",
        "lunch": "Lunch Service",
    }
    
    # Count mentions in zone reviews
    zone_review_texts = []
    for place in zone_places:
        for review in place.get("reviews", []):
            zone_review_texts.append(review.get("text", "").lower())
    
    total_reviews = len(zone_review_texts)
    if total_reviews > 0:
        for keyword, label in service_keywords.items():
            mentions = sum(1 for text in zone_review_texts if keyword in text)
            zone_share = mentions / total_reviews
            
            # Service opportunity if < 30% mention this
            if zone_share < 0.3:
                opportunities["service_opportunities"].append({
                    "label": label,
                    "kind": "latent_opportunity",
                    "zone_share": round(zone_share, 3),
                    "explanation": f"Only {round(zone_share * 100)}% of zone reviews mention {label.lower()}"
                })
    
    # Topic strengths (gap > 0.2 and n_reviews >= 3)
    for gap in topic_gaps:
        if gap["gap_vs_zone"] > 0.2 and gap["n_reviews_topic"] >= 3:
            opportunities["topic_strengths"].append({
                "topic": gap["topic"],
                "gap_vs_zone": gap["gap_vs_zone"],
                "n_reviews_topic": gap["n_reviews_topic"],
                "explanation": f"Rated {gap['gap_vs_zone']:+.2f} above zone average with {gap['n_reviews_topic']} reviews"
            })
    
    return opportunities


async def analyze_zone(
    target_place: dict,
    zone_places: list[dict]
) -> dict:
    """
    Perform complete zone analysis for a target place.
    
    Args:
        target_place: Target place with reviews
        zone_places: All competitor places with reviews
        
    Returns:
        Complete analysis result
    """
    classifier = TopicClassifier()
    
    # Compute zone summary
    zone_summary = compute_zone_summary(zone_places)
    
    # Gather all zone reviews (excluding target)
    zone_reviews = []
    for place in zone_places:
        if place["place_id"] != target_place["place_id"]:
            zone_reviews.extend(place.get("reviews", []))
    
    target_reviews = target_place.get("reviews", [])
    
    # Compute topic gaps
    topic_gaps = compute_topic_gaps(target_reviews, zone_reviews, classifier)
    
    # Detect blue ocean opportunities
    blue_ocean = detect_blue_ocean(target_place, zone_summary, topic_gaps, zone_places)
    
    # Sample reviews (up to 5)
    sample_reviews = target_reviews[:5] if target_reviews else []
    
    return {
        "zone_summary": zone_summary,
        "topic_gaps": topic_gaps,
        "sample_reviews": sample_reviews,
        "blue_ocean": blue_ocean
    }
