export interface SelectedPlace {
    place_id: string;
    name: string;
    formatted_address: string;
    lat: number;
    lng: number;
    types: string[];
    rating?: number;
    user_ratings_total?: number;
}

export interface NearbyPlace {
    place_id: string;
    name: string;
    lat: number;
    lng: number;
    rating: number;
    user_ratings_total: number;
    price_level: string;
}

export interface TargetPlace {
    place_id: string;
    name: string;
    lat: number;
    lng: number;
    rating: number;
    user_ratings_total: number;
    price_level: string;
    formatted_address?: string;
}

export interface ZoneSummary {
    avg_rating: number;
    avg_price_numeric: number;
    n_places: number;
    total_reviews?: number;
}

export interface TopicGap {
    topic: string;
    avg_rating_topic: number;
    zone_avg_rating_topic?: number;
    gap_vs_zone: number;
    n_reviews_topic: number;
    zone_n_reviews_topic?: number;
    topic_confidence?: string;
}

export interface SampleReview {
    rating: number;
    text: string;
    author_name?: string;
    relative_time_description?: string;
}

export interface PricePositioning {
    position?: string;
    target_price_level?: number | string;
    zone_avg_price_level_numeric?: number;
}

export interface ServiceOpportunity {
    label?: string;        // service opportunities carry a human label...
    feature?: string;      // ...dietary opportunities identify themselves via `feature`
    kind?: string;
    zone_share?: number;
    target_has?: boolean;
    opportunity_strength?: string;
    explanation?: string;
}

export interface TopicStrength {
    topic: string;
    gap_vs_zone: number;
    n_reviews_topic: number;
    topic_confidence?: string;
    explanation?: string;
}

export interface BlueOcean {
    price_positioning?: PricePositioning;
    service_opportunities?: ServiceOpportunity[];
    dietary_opportunities?: ServiceOpportunity[];
    topic_strengths?: TopicStrength[];
}

export interface AnalysisResult {
    ai_report: string;
    ai_model?: string;
    ai_provider?: string;
    target_place: TargetPlace;
    zone_summary: ZoneSummary;
    topic_gaps: TopicGap[];
    sample_reviews: SampleReview[];
    blue_ocean: BlueOcean;
}

export interface CompareResult {
    analysis_a: AnalysisResult;
    analysis_b: AnalysisResult;
    comparison_report: string;
    ai_model?: string;
    ai_provider?: string;
}

export type PlaceType = 'restaurant' | 'bar' | 'cafe';
