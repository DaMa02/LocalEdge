'use client';

import { useEffect, useRef } from 'react';
import type { SelectedPlace, NearbyPlace } from '@/types';

interface GoogleMapProps {
    isLoaded: boolean;
    selectedPlace: SelectedPlace | null;
    nearbyPlaces: NearbyPlace[];
    selectedBusiness: NearbyPlace | null;
    onMarkerClick?: (place: NearbyPlace) => void;
}

const DEFAULT_CENTER = { lat: 41.9028, lng: 12.4964 }; // Rome

export function GoogleMap({
    isLoaded,
    selectedPlace,
    nearbyPlaces,
    selectedBusiness,
    onMarkerClick,
}: GoogleMapProps) {
    const mapRef = useRef<HTMLDivElement>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const mapInstanceRef = useRef<any>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const markersRef = useRef<any[]>([]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const selectedMarkerRef = useRef<any>(null);

    // Initialize map
    useEffect(() => {
        if (!isLoaded || !mapRef.current || mapInstanceRef.current) return;

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const googleMaps = (window as any).google?.maps;
        if (!googleMaps) return;

        mapInstanceRef.current = new googleMaps.Map(mapRef.current, {
            center: DEFAULT_CENTER,
            zoom: 13,
            styles: [
                {
                    featureType: 'poi',
                    elementType: 'labels',
                    stylers: [{ visibility: 'off' }],
                },
            ],
        });
    }, [isLoaded]);

    // Update center when selectedPlace changes
    useEffect(() => {
        if (!mapInstanceRef.current || !selectedPlace) return;

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const googleMaps = (window as any).google?.maps;
        if (!googleMaps) return;

        mapInstanceRef.current.setCenter({
            lat: selectedPlace.lat,
            lng: selectedPlace.lng,
        });
        mapInstanceRef.current.setZoom(15);

        if (selectedMarkerRef.current) {
            selectedMarkerRef.current.setMap(null);
        }

        selectedMarkerRef.current = new googleMaps.Marker({
            position: { lat: selectedPlace.lat, lng: selectedPlace.lng },
            map: mapInstanceRef.current,
            title: selectedPlace.name,
            icon: {
                url: 'https://maps.google.com/mapfiles/ms/icons/blue-dot.png',
            },
        });
    }, [selectedPlace]);

    // Update markers when nearbyPlaces changes
    useEffect(() => {
        if (!mapInstanceRef.current) return;

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const googleMaps = (window as any).google?.maps;
        if (!googleMaps) return;

        // Clear existing markers
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        markersRef.current.forEach((marker: any) => marker.setMap(null));
        markersRef.current = [];

        // Add new markers
        nearbyPlaces.forEach(place => {
            const isSelected = selectedBusiness?.place_id === place.place_id;

            const marker = new googleMaps.Marker({
                position: { lat: place.lat, lng: place.lng },
                map: mapInstanceRef.current,
                title: place.name,
                icon: {
                    url: isSelected
                        ? 'https://maps.google.com/mapfiles/ms/icons/green-dot.png'
                        : 'https://maps.google.com/mapfiles/ms/icons/red-dot.png',
                },
            });

            marker.addListener('click', () => {
                onMarkerClick?.(place);
            });

            markersRef.current.push(marker);
        });
    }, [nearbyPlaces, selectedBusiness, onMarkerClick]);

    // Update marker styles when selectedBusiness changes
    useEffect(() => {
        markersRef.current.forEach((marker, index) => {
            const place = nearbyPlaces[index];
            if (!place) return;

            const isSelected = selectedBusiness?.place_id === place.place_id;
            marker.setIcon({
                url: isSelected
                    ? 'https://maps.google.com/mapfiles/ms/icons/green-dot.png'
                    : 'https://maps.google.com/mapfiles/ms/icons/red-dot.png',
            });
        });
    }, [selectedBusiness, nearbyPlaces]);

    if (!isLoaded) {
        return (
            <div className="w-full h-[400px] bg-muted flex items-center justify-center rounded-lg">
                <span className="text-muted-foreground">Loading map...</span>
            </div>
        );
    }

    return (
        <div
            ref={mapRef}
            className="w-full h-[400px] rounded-lg border border-border"
        />
    );
}
