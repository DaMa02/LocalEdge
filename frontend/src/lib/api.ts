import axios from 'axios';
import type { NearbyPlace, AnalysisResult, CompareResult } from '@/types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

export async function searchPlaces(
    lat: number,
    lng: number,
    radius: number,
    type: string
): Promise<NearbyPlace[]> {
    const response = await apiClient.get('/api/search_places', {
        params: { lat, lng, radius, type },
    });
    return response.data.places;
}

export async function analyzePlace(
    lat: number,
    lng: number,
    radius: number,
    type: string,
    targetPlaceId: string,
    excludedPlaceIds: string[] = []
): Promise<AnalysisResult> {
    const response = await apiClient.post('/api/analyze', {
        lat,
        lng,
        radius,
        type,
        target_place_id: targetPlaceId,
        excluded_place_ids: excludedPlaceIds,
    });
    return response.data;
}

export async function comparePlaces(
    lat: number,
    lng: number,
    radius: number,
    type: string,
    placeIdA: string,
    placeIdB: string,
    excludedPlaceIds: string[] = []
): Promise<CompareResult> {
    const response = await apiClient.post('/api/compare', {
        lat,
        lng,
        radius,
        type,
        place_id_a: placeIdA,
        place_id_b: placeIdB,
        excluded_place_ids: excludedPlaceIds,
    });
    return response.data;
}

export async function healthCheck(): Promise<{ status: string }> {
    const response = await apiClient.get('/api/health');
    return response.data;
}
