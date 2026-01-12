'use client';

import { useEffect, useRef, useCallback } from 'react';
import type { SelectedPlace } from '@/types';

interface PlaceAutocompleteProps {
    onPlaceSelect: (place: SelectedPlace) => void;
    isLoaded: boolean;
}

const BUSINESS_TYPES = ['restaurant', 'bar', 'cafe', 'food', 'meal_takeaway', 'meal_delivery'];

export function PlaceAutocomplete({ onPlaceSelect, isLoaded }: PlaceAutocompleteProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const autocompleteRef = useRef<google.maps.places.PlaceAutocompleteElement | null>(null);
    const initializingRef = useRef(false);

    const handlePlaceSelect = useCallback(async (event: Event) => {
        const placeSelectEvent = event as unknown as { placePrediction: google.maps.places.PlacePrediction };
        const placePrediction = placeSelectEvent.placePrediction;
        if (!placePrediction) return;

        try {
            const place = placePrediction.toPlace();
            await place.fetchFields({
                fields: ['id', 'displayName', 'formattedAddress', 'location', 'types', 'rating', 'userRatingCount'],
            });

            const location = place.location;
            if (!location || !place.id) return;

            const selectedPlace: SelectedPlace = {
                place_id: place.id,
                name: place.displayName || '',
                formatted_address: place.formattedAddress || '',
                lat: location.lat(),
                lng: location.lng(),
                types: place.types || [],
                rating: place.rating || 0,
                user_ratings_total: place.userRatingCount || 0,
            };

            onPlaceSelect(selectedPlace);
        } catch (error) {
            console.error('Error fetching place details:', error);
        }
    }, [onPlaceSelect]);

    useEffect(() => {
        if (!isLoaded || !containerRef.current || autocompleteRef.current || initializingRef.current) return;

        const initAutocomplete = async () => {
            initializingRef.current = true;

            try {
                await google.maps.importLibrary('places');

                const placeAutocomplete = new google.maps.places.PlaceAutocompleteElement({});

                placeAutocomplete.style.width = '100%';

                placeAutocomplete.addEventListener('gmp-select', handlePlaceSelect as EventListener);

                if (containerRef.current) {
                    containerRef.current.innerHTML = '';
                    containerRef.current.appendChild(placeAutocomplete);
                    autocompleteRef.current = placeAutocomplete;
                }
            } catch (error) {
                console.error('Error initializing PlaceAutocompleteElement:', error);
                initializingRef.current = false;
            }
        };

        initAutocomplete();

        return () => {
            if (autocompleteRef.current) {
                autocompleteRef.current.removeEventListener('gmp-select', handlePlaceSelect as EventListener);
            }
        };
    }, [isLoaded, handlePlaceSelect]);

    return (
        <div
            ref={containerRef}
            className="w-full [&>gmp-place-autocomplete]:w-full [&>gmp-place-autocomplete]:border [&>gmp-place-autocomplete]:border-input [&>gmp-place-autocomplete]:rounded-md [&>gmp-place-autocomplete]:bg-background [&>gmp-place-autocomplete]:text-foreground [&>gmp-place-autocomplete]:shadow-sm [&>gmp-place-autocomplete]:focus-within:ring-2 [&>gmp-place-autocomplete]:focus-within:ring-ring"
        />
    );
}

export function isBusiness(types: string[]): boolean {
    return types.some(type => BUSINESS_TYPES.includes(type));
}
