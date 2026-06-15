'use client';

import { useState, useCallback, useEffect } from 'react';
import { toast } from 'sonner';
import { useGoogleMaps } from '@/hooks/useGoogleMaps';
import { searchPlaces, analyzePlace, comparePlaces } from '@/lib/api';
import { PlaceAutocomplete } from '@/components/PlaceAutocomplete';
import { GoogleMap } from '@/components/GoogleMap';
import { SearchControls } from '@/components/SearchControls';
import { PlacesList } from '@/components/PlacesList';
import { AnalysisResults } from '@/components/AnalysisResults';
import { CompareResults } from '@/components/CompareResults';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import type { SelectedPlace, NearbyPlace, AnalysisResult, CompareResult, PlaceType } from '@/types';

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
  const [excludedPlaceIds, setExcludedPlaceIds] = useState<Set<string>>(new Set());
  const [selectedBusiness, setSelectedBusiness] = useState<NearbyPlace | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [showCompetitorSelector, setShowCompetitorSelector] = useState(false);
  const [compareTargetBId, setCompareTargetBId] = useState<string>('');
  const [compareResult, setCompareResult] = useState<CompareResult | null>(null);
  const [isComparing, setIsComparing] = useState(false);

  const isBusiness = selectedPlace ? isBusinessPlace(selectedPlace) : false;

  // Filtered places (excluding deselected ones)
  const includedPlaces = nearbyPlaces.filter(p => !excludedPlaceIds.has(p.place_id));

  // Auto-search when a business is selected or radius/type changes
  useEffect(() => {
    if (selectedPlace && isBusiness) {
      handleSearch();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedPlace?.place_id, radius, placeType]);

  // If the chosen comparison competitor (B) is excluded from the set, clear it.
  useEffect(() => {
    if (compareTargetBId && excludedPlaceIds.has(compareTargetBId)) {
      setCompareTargetBId('');
    }
  }, [excludedPlaceIds, compareTargetBId]);

  const handlePlaceSelect = useCallback((place: SelectedPlace) => {
    setSelectedPlace(place);
    setNearbyPlaces([]);
    setExcludedPlaceIds(new Set());
    setAnalysisResult(null);
    setCompareResult(null);
    setCompareTargetBId('');
    setShowCompetitorSelector(false);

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
    // A new nearby search invalidates any displayed comparison and the B pick.
    setCompareResult(null);
    setCompareTargetBId('');

    try {
      const places = await searchPlaces(
        selectedPlace.lat,
        selectedPlace.lng,
        radius,
        placeType
      );
      setNearbyPlaces(places);
      setExcludedPlaceIds(new Set());

      // If the selected place is a business and in the results, keep it selected
      if (isBusiness && selectedBusiness) {
        const found = places.find(p => p.place_id === selectedBusiness.place_id);
        if (!found) {
          // Business not in search results, that's fine - it will be analyzed separately
        }
      } else {
        setSelectedBusiness(null);
      }
    } catch {
      toast.error('Search failed', {
        description: 'Could not fetch nearby places. Please try again.',
      });
    } finally {
      setIsSearching(false);
    }
  }, [selectedPlace, radius, placeType, isBusiness, selectedBusiness]);

  const handleAnalyze = useCallback(async () => {
    if (!selectedPlace || !selectedBusiness) return;

    setIsAnalyzing(true);
    setCompareResult(null);

    try {
      const result = await analyzePlace(
        selectedPlace.lat,
        selectedPlace.lng,
        radius,
        placeType,
        selectedBusiness.place_id,
        Array.from(excludedPlaceIds)
      );
      setAnalysisResult(result);
      setShowCompetitorSelector(false);
    } catch {
      toast.error('Analysis failed', {
        description: 'Could not analyze the place. Please try again.',
      });
    } finally {
      setIsAnalyzing(false);
    }
  }, [selectedPlace, selectedBusiness, radius, placeType, excludedPlaceIds]);

  const handleCompare = useCallback(async () => {
    if (!selectedPlace || !selectedBusiness || !compareTargetBId) return;
    if (compareTargetBId === selectedBusiness.place_id) {
      toast.error('Pick two different places to compare');
      return;
    }

    setIsComparing(true);
    setAnalysisResult(null);

    try {
      const result = await comparePlaces(
        selectedPlace.lat,
        selectedPlace.lng,
        radius,
        placeType,
        selectedBusiness.place_id,
        compareTargetBId,
        Array.from(excludedPlaceIds)
      );
      setCompareResult(result);
      setShowCompetitorSelector(false);
    } catch {
      toast.error('Comparison failed', {
        description: 'Could not compare the two places. Please try again.',
      });
    } finally {
      setIsComparing(false);
    }
  }, [selectedPlace, selectedBusiness, compareTargetBId, radius, placeType, excludedPlaceIds]);

  const handleSelectBusiness = useCallback((place: NearbyPlace) => {
    setSelectedBusiness(place);
    // If the new business A equals the chosen competitor B, clear B.
    setCompareTargetBId(prev => (prev === place.place_id ? '' : prev));
  }, []);

  const handleMarkerClick = useCallback((place: NearbyPlace) => {
    setSelectedBusiness(place);
    setCompareTargetBId(prev => (prev === place.place_id ? '' : prev));
  }, []);

  const togglePlaceExclusion = useCallback((placeId: string) => {
    setExcludedPlaceIds(prev => {
      const newSet = new Set(prev);
      if (newSet.has(placeId)) {
        newSet.delete(placeId);
      } else {
        newSet.add(placeId);
      }
      return newSet;
    });
  }, []);

  const selectAllPlaces = useCallback(() => {
    setExcludedPlaceIds(new Set());
  }, []);

  const deselectAllPlaces = useCallback(() => {
    setExcludedPlaceIds(new Set(nearbyPlaces.map(p => p.place_id)));
  }, [nearbyPlaces]);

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
      <header className="border-b border-border bg-card no-print">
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
          <div className="space-y-4 no-print">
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
                nearbyPlaces={includedPlaces}
                selectedBusiness={selectedBusiness}
                radius={radius}
                onMarkerClick={handleMarkerClick}
              />
            </div>

            {/* Competitor Selector Toggle */}
            {nearbyPlaces.length > 0 && (
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">
                  {includedPlaces.length} of {nearbyPlaces.length} competitors included
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowCompetitorSelector(!showCompetitorSelector)}
                >
                  {showCompetitorSelector ? 'Hide' : 'Edit'} Selection
                </Button>
              </div>
            )}

            {/* Competitor Selector Panel */}
            {showCompetitorSelector && nearbyPlaces.length > 0 && (
              <Card>
                <CardHeader className="py-3">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-sm">Select Competitors to Include</CardTitle>
                    <div className="flex gap-2">
                      <Button variant="ghost" size="sm" onClick={selectAllPlaces}>
                        Select All
                      </Button>
                      <Button variant="ghost" size="sm" onClick={deselectAllPlaces}>
                        Deselect All
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="pt-0">
                  <ScrollArea className="h-[200px]">
                    <div className="space-y-2">
                      {nearbyPlaces.map((place) => {
                        const isExcluded = excludedPlaceIds.has(place.place_id);
                        const isTarget = place.place_id === selectedBusiness?.place_id;

                        return (
                          <div
                            key={place.place_id}
                            className={`flex items-center gap-3 p-2 rounded-lg transition-colors ${isExcluded ? 'opacity-50 bg-muted/50' : 'bg-muted'
                              } ${isTarget ? 'ring-2 ring-primary' : ''}`}
                          >
                            <Checkbox
                              checked={!isExcluded}
                              onCheckedChange={() => togglePlaceExclusion(place.place_id)}
                            />
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium truncate">{place.name}</p>
                              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                                <span>⭐ {place.rating?.toFixed(1) || 'N/A'}</span>
                                <span>({place.user_ratings_total || 0} reviews)</span>
                              </div>
                            </div>
                            {isTarget && (
                              <Badge variant="default" className="text-xs">Target</Badge>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            )}

            {/* Places List */}
            {!showCompetitorSelector && nearbyPlaces.length > 0 && (
              <PlacesList
                places={includedPlaces}
                selectedBusiness={selectedBusiness}
                onSelectPlace={handleSelectBusiness}
              />
            )}

            {/* Compare two places (A = selected business, B = a competitor) */}
            {selectedBusiness &&
              includedPlaces.filter(p => p.place_id !== selectedBusiness.place_id).length > 0 && (
                <Card>
                  <CardHeader className="py-3">
                    <CardTitle className="text-sm">⚔️ Compare two places</CardTitle>
                  </CardHeader>
                  <CardContent className="pt-0 space-y-2">
                    <p className="text-xs text-muted-foreground">
                      A: <span className="font-medium">{selectedBusiness.name}</span>
                    </p>
                    <Select value={compareTargetBId} onValueChange={setCompareTargetBId}>
                      <SelectTrigger>
                        <SelectValue placeholder="Select competitor B" />
                      </SelectTrigger>
                      <SelectContent>
                        {includedPlaces
                          .filter(p => p.place_id !== selectedBusiness.place_id)
                          .map(p => (
                            <SelectItem key={p.place_id} value={p.place_id}>
                              {p.name}
                            </SelectItem>
                          ))}
                      </SelectContent>
                    </Select>
                    <Button
                      className="w-full"
                      disabled={!compareTargetBId || isComparing}
                      onClick={handleCompare}
                    >
                      {isComparing ? 'Comparing…' : 'Compare A vs B'}
                    </Button>
                  </CardContent>
                </Card>
              )}
          </div>

          {/* Right Column - scrollable */}
          <div className="lg:max-h-[calc(100vh-200px)] lg:overflow-y-auto print-area">
            {compareResult || isComparing ? (
              <CompareResults result={compareResult} isLoading={isComparing} />
            ) : (
              <AnalysisResults
                selectedBusiness={selectedBusiness}
                analysisResult={analysisResult}
                isLoading={isAnalyzing}
              />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
