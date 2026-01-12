'use client';

import { useState, useCallback } from 'react';
import { toast } from 'sonner';
import { useGoogleMaps } from '@/hooks/useGoogleMaps';
import { searchPlaces, analyzePlace } from '@/lib/api';
import { PlaceAutocomplete } from '@/components/PlaceAutocomplete';
import { GoogleMap } from '@/components/GoogleMap';
import { SearchControls } from '@/components/SearchControls';
import { PlacesList } from '@/components/PlacesList';
import { AnalysisResults } from '@/components/AnalysisResults';
import type { SelectedPlace, NearbyPlace, AnalysisResult, PlaceType } from '@/types';

const BUSINESS_TYPES = ['restaurant', 'bar', 'cafe', 'food'];

function isBusinessPlace(place: SelectedPlace): boolean {
  return place.types.some((type) => BUSINESS_TYPES.includes(type));
}

export default function Home() {
  const { isLoaded, loadError } = useGoogleMaps();

  const [selectedPlace, setSelectedPlace] = useState<SelectedPlace | null>(null);
  const [radius, setRadius] = useState(800);
  const [placeType, setPlaceType] = useState<PlaceType>('restaurant');
  const [nearbyPlaces, setNearbyPlaces] = useState<NearbyPlace[]>([]);
  const [selectedBusiness, setSelectedBusiness] = useState<NearbyPlace | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const isBusiness = selectedPlace ? isBusinessPlace(selectedPlace) : false;

  const handlePlaceSelect = useCallback((place: SelectedPlace) => {
    setSelectedPlace(place);
    setNearbyPlaces([]);
    setAnalysisResult(null);

    if (isBusinessPlace(place)) {
      const businessPlace: NearbyPlace = {
        place_id: place.place_id,
        name: place.name,
        lat: place.lat,
        lng: place.lng,
        rating: place.rating || 0,
        user_ratings_total: place.user_ratings_total || 0,
        price_level: '',
      };
      setSelectedBusiness(businessPlace);
    } else {
      setSelectedBusiness(null);
    }
  }, []);

  const handleSearch = useCallback(async () => {
    if (!selectedPlace) return;

    setIsSearching(true);
    setAnalysisResult(null);

    try {
      const places = await searchPlaces(
        selectedPlace.lat,
        selectedPlace.lng,
        radius,
        placeType
      );
      setNearbyPlaces(places);
      setSelectedBusiness(null);
    } catch (error) {
      toast.error('Search failed', {
        description: 'Could not fetch nearby places. Please try again.',
      });
    } finally {
      setIsSearching(false);
    }
  }, [selectedPlace, radius, placeType]);

  const handleAnalyze = useCallback(async () => {
    if (!selectedPlace || !selectedBusiness) return;

    setIsAnalyzing(true);

    try {
      const result = await analyzePlace(
        selectedPlace.lat,
        selectedPlace.lng,
        radius,
        placeType,
        selectedBusiness.place_id
      );
      setAnalysisResult(result);
    } catch (error) {
      toast.error('Analysis failed', {
        description: 'Could not analyze the place. Please try again.',
      });
    } finally {
      setIsAnalyzing(false);
    }
  }, [selectedPlace, selectedBusiness, radius, placeType]);

  const handleSelectBusiness = useCallback((place: NearbyPlace) => {
    setSelectedBusiness(place);
  }, []);

  const handleMarkerClick = useCallback((place: NearbyPlace) => {
    setSelectedBusiness(place);
  }, []);

  if (loadError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="text-center p-6">
          <h1 className="text-2xl font-bold text-destructive mb-2">Error Loading Maps</h1>
          <p className="text-muted-foreground">{loadError}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card">
        <div className="container mx-auto px-4 py-6">
          <div className="flex justify-center mb-4">
            <h1 className="text-3xl font-bold text-primary">LocalEdge</h1>
          </div>
          <p className="text-sm text-muted-foreground text-center mb-4">
            Analyze a place&apos;s local competitive landscape from Google reviews—radius insights, topic gaps, and actionable positioning recommendations.
          </p>
          <PlaceAutocomplete
            isLoaded={isLoaded}
            onPlaceSelect={handlePlaceSelect}
          />
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left Column */}
          <div className="space-y-4">
            {/* Selected Place Info */}
            {selectedPlace && (
              <div className="rounded-lg border border-border bg-card p-4">
                <h2 className="font-semibold text-foreground">{selectedPlace.name}</h2>
                <p className="text-sm text-muted-foreground">
                  {selectedPlace.formatted_address}
                </p>
                {isBusiness && (
                  <span className="inline-block mt-2 text-xs bg-primary/10 text-primary px-2 py-1 rounded">
                    Business detected
                  </span>
                )}
              </div>
            )}

            {/* Controls */}
            {selectedPlace && (
              <SearchControls
                radius={radius}
                placeType={placeType}
                onRadiusChange={setRadius}
                onPlaceTypeChange={setPlaceType}
                onSearch={handleSearch}
                onAnalyze={handleAnalyze}
                showSearchButton={!isBusiness}
                showAnalyzeButton={!!selectedBusiness}
                isSearching={isSearching}
                isAnalyzing={isAnalyzing}
                searchDisabled={!selectedPlace}
                analyzeDisabled={!selectedBusiness}
              />
            )}

            {/* Map */}
            <div className="h-[400px] rounded-lg overflow-hidden border border-border">
              <GoogleMap
                isLoaded={isLoaded}
                selectedPlace={selectedPlace}
                nearbyPlaces={nearbyPlaces}
                selectedBusiness={selectedBusiness}
                onMarkerClick={handleMarkerClick}
              />
            </div>

            {/* Places List */}
            {nearbyPlaces.length > 0 && (
              <PlacesList
                places={nearbyPlaces}
                selectedBusiness={selectedBusiness}
                onSelectPlace={handleSelectBusiness}
              />
            )}
          </div>

          {/* Right Column - scrollable */}
          <div className="lg:max-h-[calc(100vh-200px)] lg:overflow-y-auto">
            <AnalysisResults
              selectedBusiness={selectedBusiness}
              analysisResult={analysisResult}
              isLoading={isAnalyzing}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
