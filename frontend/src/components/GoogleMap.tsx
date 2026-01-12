'use client';

import { useEffect, useRef } from 'react';
import type { SelectedPlace, NearbyPlace } from '@/types';

interface GoogleMapProps {
    isLoaded: boolean;
    selectedPlace: SelectedPlace | null;
    nearbyPlaces: NearbyPlace[];
    selectedBusiness: NearbyPlace | null;
    radius?: number;
    onMarkerClick?: (place: NearbyPlace) => void;
}

const DEFAULT_CENTER = { lat: 41.9028, lng: 12.4964 }; // Rome

export function GoogleMap({
    isLoaded,
    selectedPlace,
    nearbyPlaces,
    selectedBusiness,
    radius = 800,
    onMarkerClick,
}: GoogleMapProps) {
    const mapRef = useRef<HTMLDivElement>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const mapInstanceRef = useRef<any>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const markersRef = useRef<any[]>([]);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const selectedMarkerRef = useRef<any>(null);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const circleRef = useRef<any>(null);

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

    // Update center, marker and circle when selectedPlace changes
    useEffect(() => {
        if (!mapInstanceRef.current || !selectedPlace) return;

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const googleMaps = (window as any).google?.maps;
        if (!googleMaps) return;

        mapInstanceRef.current.setCenter({
            lat: selectedPlace.lat,
            lng: selectedPlace.lng,
        });

        // Adjust zoom based on radius
        const zoomLevel = radius <= 400 ? 16 : radius <= 800 ? 15 : radius <= 1500 ? 14 : 13;
        mapInstanceRef.current.setZoom(zoomLevel);

        // Clear and recreate selected marker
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
            zIndex: 1000, // Keep on top
        });

        // Clear and recreate radius circle
        if (circleRef.current) {
            circleRef.current.setMap(null);
        }

        circleRef.current = new googleMaps.Circle({
            strokeColor: '#3b82f6',
            strokeOpacity: 0.8,
            strokeWeight: 2,
            fillColor: '#3b82f6',
            fillOpacity: 0.1,
            map: mapInstanceRef.current,
            center: { lat: selectedPlace.lat, lng: selectedPlace.lng },
            radius: radius,
        });
    }, [selectedPlace, radius]);

    // Update circle radius when radius prop changes
    useEffect(() => {
        if (!circleRef.current || !selectedPlace) return;

        circleRef.current.setRadius(radius);

        // Also update zoom
        if (mapInstanceRef.current) {
            const zoomLevel = radius <= 400 ? 16 : radius <= 800 ? 15 : radius <= 1500 ? 14 : 13;
            mapInstanceRef.current.setZoom(zoomLevel);
        }
    }, [radius, selectedPlace]);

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

        // Add new markers for competitors
        nearbyPlaces.forEach(place => {
            const isSelected = selectedBusiness?.place_id === place.place_id;
            const isTarget = selectedPlace?.place_id === place.place_id;

            // Don't show duplicate marker for target place
            if (isTarget) return;

            const marker = new googleMaps.Marker({
                position: { lat: place.lat, lng: place.lng },
                map: mapInstanceRef.current,
                title: `${place.name} (⭐ ${place.rating?.toFixed(1) || 'N/A'})`,
                icon: {
                    url: isSelected
                        ? 'https://maps.google.com/mapfiles/ms/icons/green-dot.png'
                        : 'https://maps.google.com/mapfiles/ms/icons/red-dot.png',
                },
                zIndex: isSelected ? 999 : 1,
            });

            // Add info window on hover
            const infoWindow = new googleMaps.InfoWindow({
                content: `<div style="padding: 4px; font-family: system-ui;">
                    <strong>${place.name}</strong><br/>
                    <span>⭐ ${place.rating?.toFixed(1) || 'N/A'}</span>
                    ${place.user_ratings_total ? ` (${place.user_ratings_total} reviews)` : ''}
                </div>`,
            });

            marker.addListener('mouseover', () => {
                infoWindow.open(mapInstanceRef.current, marker);
            });

            marker.addListener('mouseout', () => {
                infoWindow.close();
            });

            marker.addListener('click', () => {
                onMarkerClick?.(place);
            });

            markersRef.current.push(marker);
        });
    }, [nearbyPlaces, selectedBusiness, selectedPlace, onMarkerClick]);

    // Update marker styles when selectedBusiness changes
    useEffect(() => {
        markersRef.current.forEach((marker, index) => {
            const place = nearbyPlaces.filter(p => p.place_id !== selectedPlace?.place_id)[index];
            if (!place) return;

            const isSelected = selectedBusiness?.place_id === place.place_id;
            marker.setIcon({
                url: isSelected
                    ? 'https://maps.google.com/mapfiles/ms/icons/green-dot.png'
                    : 'https://maps.google.com/mapfiles/ms/icons/red-dot.png',
            });
            marker.setZIndex(isSelected ? 999 : 1);
        });
    }, [selectedBusiness, nearbyPlaces, selectedPlace]);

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
