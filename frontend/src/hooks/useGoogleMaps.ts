'use client';

import { useState, useEffect, useRef } from 'react';

declare global {
    interface Window {
        google?: typeof google;
    }
}

export function useGoogleMaps() {
    const [isLoaded, setIsLoaded] = useState(false);
    const [loadError, setLoadError] = useState<string | null>(null);
    const initializingRef = useRef(false);

    useEffect(() => {
        if (typeof window === 'undefined') return;

        if (window.google?.maps && 'importLibrary' in window.google.maps) {
            setIsLoaded(true);
            return;
        }

        if (initializingRef.current) return;
        initializingRef.current = true;

        const apiKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || '';

        if (!apiKey) {
            setLoadError('Google Maps API key is missing. Please set NEXT_PUBLIC_GOOGLE_MAPS_API_KEY.');
            return;
        }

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
