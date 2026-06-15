'use client';

import { useState, useEffect, useRef } from 'react';

declare global {
    interface Window {
        google?: typeof google;
    }
}

function mapsReady(): boolean {
    return (
        typeof window !== 'undefined' &&
        !!window.google?.maps &&
        'importLibrary' in window.google.maps
    );
}

const MISSING_KEY_ERROR =
    'Google Maps API key is missing. Please set NEXT_PUBLIC_GOOGLE_MAPS_API_KEY.';

// Reads only the (build-time inlined) env var, so it is identical on server and
// client -> safe as a lazy initial state, no hydration mismatch.
function initialError(): string | null {
    return process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY ? null : MISSING_KEY_ERROR;
}

export function useGoogleMaps() {
    // Lazy initial state avoids a synchronous setState inside the effect when
    // the Maps script is already present (e.g. fast refresh / re-mount).
    const [isLoaded, setIsLoaded] = useState<boolean>(mapsReady);
    const [loadError, setLoadError] = useState<string | null>(initialError);
    const initializingRef = useRef(false);

    useEffect(() => {
        if (typeof window === 'undefined') return;

        // Already available (covered by the lazy initial state) -> nothing to do.
        if (mapsReady()) return;

        if (initializingRef.current) return;
        initializingRef.current = true;

        const apiKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || '';

        // Missing-key error is already set by the lazy initial state.
        if (!apiKey) return;

        const existingScript = document.querySelector('script[src*="maps.googleapis.com"]');
        if (existingScript) {
            const checkLoaded = () => {
                if (window.google?.maps && 'importLibrary' in window.google.maps) {
                    setIsLoaded(true);
                } else {
                    setTimeout(checkLoaded, 100);
                }
            };
            checkLoaded();
            return;
        }

        const script = document.createElement('script');
        script.src = `https://maps.googleapis.com/maps/api/js?key=${apiKey}&libraries=places,marker&loading=async`;
        script.async = true;
        script.defer = true;

        script.onload = () => {
            const checkLoaded = () => {
                if (window.google?.maps && 'importLibrary' in window.google.maps) {
                    setIsLoaded(true);
                } else {
                    setTimeout(checkLoaded, 100);
                }
            };
            checkLoaded();
        };
        script.onerror = () => setLoadError('Failed to load Google Maps API');

        document.head.appendChild(script);
    }, []);

    return { isLoaded, loadError };
}
