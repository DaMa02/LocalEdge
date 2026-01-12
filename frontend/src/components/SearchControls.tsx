'use client';

import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from '@/components/ui/select';
import type { PlaceType } from '@/types';

interface SearchControlsProps {
    radius: number;
    onRadiusChange: (value: number) => void;
    placeType: PlaceType;
    onPlaceTypeChange: (value: PlaceType) => void;
    showSearchButton: boolean;
    showAnalyzeButton: boolean;
    onSearch: () => void;
    onAnalyze: () => void;
    isSearching: boolean;
    isAnalyzing: boolean;
    searchDisabled: boolean;
    analyzeDisabled: boolean;
}

export function SearchControls({
    radius,
    onRadiusChange,
    placeType,
    onPlaceTypeChange,
    showSearchButton,
    showAnalyzeButton,
    onSearch,
    onAnalyze,
    isSearching,
    isAnalyzing,
    searchDisabled,
    analyzeDisabled,
}: SearchControlsProps) {
    return (
        <div className="space-y-4">
            <div className="space-y-2">
                <Label>Radius: {radius}m</Label>
                <Slider
                    value={[radius]}
                    onValueChange={([value]) => onRadiusChange(value)}
                    min={200}
                    max={3000}
                    step={100}
                    className="w-full"
                />
            </div>

            <div className="space-y-2">
                <Label>Place Type</Label>
                <Select value={placeType} onValueChange={(v) => onPlaceTypeChange(v as PlaceType)}>
                    <SelectTrigger>
                        <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectItem value="restaurant">Restaurant</SelectItem>
                        <SelectItem value="bar">Bar</SelectItem>
                        <SelectItem value="cafe">Cafe</SelectItem>
                    </SelectContent>
                </Select>
            </div>

            <div className="flex flex-col gap-2">
                {showSearchButton && (
                    <Button
                        onClick={onSearch}
                        disabled={searchDisabled || isSearching}
                        className="w-full"
                    >
                        {isSearching ? 'Searching...' : 'Search nearby places'}
                    </Button>
                )}

                {showAnalyzeButton && (
                    <Button
                        onClick={onAnalyze}
                        disabled={analyzeDisabled || isAnalyzing}
                        variant="default"
                        className="w-full"
                    >
                        {isAnalyzing ? 'Analyzing...' : 'Analyze this place'}
                    </Button>
                )}
            </div>
        </div>
    );
}
