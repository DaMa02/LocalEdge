'use client';

import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@/components/ui/table';
import { cn } from '@/lib/utils';
import type { NearbyPlace } from '@/types';

interface PlacesListProps {
    places: NearbyPlace[];
    selectedBusiness: NearbyPlace | null;
    onSelectPlace: (place: NearbyPlace) => void;
}

function formatPriceLevel(priceLevel: string): string {
    const levelMap: Record<string, string> = {
        PRICE_LEVEL_FREE: 'Free',
        PRICE_LEVEL_INEXPENSIVE: '$',
        PRICE_LEVEL_MODERATE: '$$',
        PRICE_LEVEL_EXPENSIVE: '$$$',
        PRICE_LEVEL_VERY_EXPENSIVE: '$$$$',
    };
    return levelMap[priceLevel] || priceLevel || 'N/A';
}

export function PlacesList({ places, selectedBusiness, onSelectPlace }: PlacesListProps) {
    if (places.length === 0) {
        return null;
    }

    return (
        <div className="rounded-lg border border-border overflow-hidden">
            <Table>
                <TableHeader>
                    <TableRow>
                        <TableHead>Name</TableHead>
                        <TableHead className="text-center">Rating</TableHead>
                        <TableHead className="text-center">Reviews</TableHead>
                        <TableHead className="text-center">Price</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {places.map((place) => (
                        <TableRow
                            key={place.place_id}
                            onClick={() => onSelectPlace(place)}
                            className={cn(
                                'cursor-pointer transition-colors',
                                selectedBusiness?.place_id === place.place_id
                                    ? 'bg-primary/10'
                                    : 'hover:bg-muted'
                            )}
                        >
                            <TableCell className="font-medium">{place.name}</TableCell>
                            <TableCell className="text-center">
                                {place.rating ? place.rating.toFixed(1) : 'N/A'}
                            </TableCell>
                            <TableCell className="text-center">
                                {place.user_ratings_total || 0}
                            </TableCell>
                            <TableCell className="text-center">
                                {formatPriceLevel(place.price_level)}
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
        </div>
    );
}
