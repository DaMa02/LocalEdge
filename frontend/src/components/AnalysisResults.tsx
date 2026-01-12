'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { AnalysisResult, NearbyPlace, SelectedPlace, BlueOcean } from '@/types';

interface AnalysisResultsProps {
    selectedBusiness: NearbyPlace | SelectedPlace | null;
    analysisResult: AnalysisResult | null;
    isLoading: boolean;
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

function formatNumber(value: unknown, decimals: number = 2): string {
    if (value === undefined || value === null || value === '') return 'N/A';
    const num = typeof value === 'number' ? value : parseFloat(String(value));
    if (isNaN(num)) return 'N/A';
    return num.toFixed(decimals);
}

function formatGap(value: unknown): string {
    if (value === undefined || value === null || value === '') return 'N/A';
    const num = typeof value === 'number' ? value : parseFloat(String(value));
    if (isNaN(num)) return 'N/A';
    const sign = num > 0 ? '+' : '';
    return `${sign}${num.toFixed(2)}`;
}

function formatPercent(value: number | undefined | null): string {
    if (value === undefined || value === null) return 'N/A';
    return `${(value * 100).toFixed(0)}%`;
}

export function AnalysisResults({
    selectedBusiness,
    analysisResult,
    isLoading,
}: AnalysisResultsProps) {
    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="text-center space-y-4">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto" />
                    <p className="text-muted-foreground">Analyzing place...</p>
                    <p className="text-sm text-muted-foreground">This may take a moment</p>
                </div>
            </div>
        );
    }

    if (!selectedBusiness) {
        return (
            <div className="flex items-center justify-center h-64 text-muted-foreground">
                <p>Select a place to see analysis</p>
            </div>
        );
    }

    const businessRating = 'rating' in selectedBusiness ? selectedBusiness.rating : null;
    const businessReviews = 'user_ratings_total' in selectedBusiness ? selectedBusiness.user_ratings_total : null;
    const businessPrice = 'price_level' in selectedBusiness ? selectedBusiness.price_level : null;

    const blueOcean = analysisResult?.blue_ocean as BlueOcean | undefined;

    return (
        <ScrollArea className="h-[calc(100vh-200px)]">
            <div className="space-y-6 pr-4">
                {/* Selected Business Card */}
                <Card>
                    <CardHeader>
                        <CardTitle className="text-lg">Selected Business</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <h3 className="font-semibold text-xl">{selectedBusiness.name}</h3>
                        <div className="flex gap-4 mt-2 text-sm text-muted-foreground">
                            {businessRating && (
                                <span>⭐ {businessRating.toFixed(1)}</span>
                            )}
                            {businessReviews !== null && (
                                <span>{businessReviews} reviews</span>
                            )}
                            {businessPrice && (
                                <span>{formatPriceLevel(businessPrice)}</span>
                            )}
                        </div>
                    </CardContent>
                </Card>

                {analysisResult && (
                    <>
                        {/* AI Report */}
                        <Card>
                            <CardHeader>
                                <CardTitle className="text-lg">AI Report</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="prose prose-sm max-w-none dark:prose-invert prose-headings:text-foreground prose-p:text-foreground prose-li:text-foreground prose-strong:text-foreground prose-table:text-foreground">
                                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                        {analysisResult.ai_report}
                                    </ReactMarkdown>
                                </div>
                            </CardContent>
                        </Card>

                        {/* Zone Summary */}
                        <Card>
                            <CardHeader>
                                <CardTitle className="text-lg">Zone Summary</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="grid grid-cols-2 gap-4">
                                    <div className="text-center p-3 bg-muted rounded-lg">
                                        <p className="text-2xl font-bold">
                                            {analysisResult.zone_summary.avg_rating?.toFixed(1) || 'N/A'}
                                        </p>
                                        <p className="text-sm text-muted-foreground">Avg Rating</p>
                                    </div>
                                    <div className="text-center p-3 bg-muted rounded-lg">
                                        <p className="text-2xl font-bold">
                                            {analysisResult.zone_summary.n_places || 0}
                                        </p>
                                        <p className="text-sm text-muted-foreground">Places</p>
                                    </div>
                                    <div className="text-center p-3 bg-muted rounded-lg col-span-2">
                                        <p className="text-2xl font-bold">
                                            {analysisResult.zone_summary.avg_price_numeric?.toFixed(2) || 'N/A'}
                                        </p>
                                        <p className="text-sm text-muted-foreground">Avg Price Level</p>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* Topic Gaps */}
                        {analysisResult.topic_gaps && analysisResult.topic_gaps.length > 0 && (
                            <Card>
                                <CardHeader>
                                    <CardTitle className="text-lg">Topic Gaps</CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <Table>
                                        <TableHeader>
                                            <TableRow>
                                                <TableHead>Topic</TableHead>
                                                <TableHead className="text-center">Avg Rating</TableHead>
                                                <TableHead className="text-center">Gap vs Zone</TableHead>
                                                <TableHead className="text-center">Reviews</TableHead>
                                            </TableRow>
                                        </TableHeader>
                                        <TableBody>
                                            {analysisResult.topic_gaps.map((gap, index) => {
                                                const topicName = gap.topic ?? 'N/A';
                                                const gapValue = gap.gap_vs_zone;

                                                return (
                                                    <TableRow key={index}>
                                                        <TableCell className="font-medium">{topicName.replace('_', ' ')}</TableCell>
                                                        <TableCell className="text-center">
                                                            {gap.avg_rating_topic?.toFixed(1) || 'N/A'}
                                                        </TableCell>
                                                        <TableCell className="text-center">
                                                            <Badge
                                                                variant={gapValue > 0 ? 'default' : 'destructive'}
                                                                className={gapValue > 0 ? 'bg-green-600 hover:bg-green-700' : ''}
                                                            >
                                                                {formatGap(gapValue)}
                                                            </Badge>
                                                        </TableCell>
                                                        <TableCell className="text-center">
                                                            {gap.n_reviews_topic || 0}
                                                        </TableCell>
                                                    </TableRow>
                                                );
                                            })}
                                        </TableBody>
                                    </Table>
                                </CardContent>
                            </Card>
                        )}

                        {/* Sample Reviews */}
                        {analysisResult.sample_reviews && analysisResult.sample_reviews.length > 0 && (
                            <Card>
                                <CardHeader>
                                    <CardTitle className="text-lg">Sample Reviews</CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <div className="space-y-4">
                                        {analysisResult.sample_reviews.map((review, index) => (
                                            <div key={index}>
                                                <div className="flex items-center gap-2 mb-1">
                                                    <Badge variant="outline">⭐ {review.rating}</Badge>
                                                    {review.author_name && (
                                                        <span className="text-sm text-muted-foreground">
                                                            {review.author_name}
                                                        </span>
                                                    )}
                                                </div>
                                                <p className="text-sm">{review.text}</p>
                                                {index < analysisResult.sample_reviews.length - 1 && (
                                                    <Separator className="mt-4" />
                                                )}
                                            </div>
                                        ))}
                                    </div>
                                </CardContent>
                            </Card>
                        )}

                        {/* Blue Ocean Opportunities */}
                        {blueOcean && Object.keys(blueOcean).length > 0 && (
                            <Card>
                                <CardHeader>
                                    <CardTitle className="text-lg">Blue Ocean Opportunities</CardTitle>
                                </CardHeader>
                                <CardContent className="space-y-6">
                                    {/* Price Positioning */}
                                    <div>
                                        <h4 className="font-semibold mb-2">Price Positioning</h4>
                                        {blueOcean.price_positioning ? (
                                            <div className="bg-muted p-4 rounded-lg space-y-2">
                                                <div className="flex justify-between">
                                                    <span className="text-muted-foreground">Position:</span>
                                                    <span className="font-medium">{blueOcean.price_positioning.position || 'N/A'}</span>
                                                </div>
                                                <div className="flex justify-between">
                                                    <span className="text-muted-foreground">Target Price Level:</span>
                                                    <span className="font-medium">
                                                        {formatNumber(blueOcean.price_positioning.target_price_level)}
                                                    </span>
                                                </div>
                                                <div className="flex justify-between">
                                                    <span className="text-muted-foreground">Zone Avg Price Level:</span>
                                                    <span className="font-medium">
                                                        {formatNumber(blueOcean.price_positioning.zone_avg_price_level_numeric)}
                                                    </span>
                                                </div>
                                            </div>
                                        ) : (
                                            <p className="text-muted-foreground text-sm">Not enough data</p>
                                        )}
                                    </div>

                                    <Separator />

                                    {/* Service Opportunities */}
                                    <div>
                                        <h4 className="font-semibold mb-2">Service Opportunities</h4>
                                        {blueOcean.service_opportunities && blueOcean.service_opportunities.length > 0 ? (
                                            <div className="space-y-3">
                                                {blueOcean.service_opportunities.map((opp, index) => (
                                                    <div key={index} className="bg-muted p-3 rounded-lg">
                                                        <div className="flex items-center gap-2 mb-1">
                                                            <span className="font-medium">{opp.label}</span>
                                                            <Badge variant="outline" className="text-xs">
                                                                {opp.kind === 'differentiator' ? 'Differentiator' : 'Latent Opportunity'}
                                                            </Badge>
                                                            {opp.zone_share !== undefined && (
                                                                <Badge variant="secondary" className="text-xs">
                                                                    {formatPercent(opp.zone_share)} zone share
                                                                </Badge>
                                                            )}
                                                        </div>
                                                        {opp.explanation && (
                                                            <p className="text-sm text-muted-foreground">{opp.explanation}</p>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        ) : (
                                            <p className="text-muted-foreground text-sm">No service opportunities detected.</p>
                                        )}
                                    </div>

                                    <Separator />

                                    {/* Topic Strengths */}
                                    <div>
                                        <h4 className="font-semibold mb-2">Topic Strengths</h4>
                                        {blueOcean.topic_strengths && blueOcean.topic_strengths.length > 0 ? (
                                            <div className="grid gap-3">
                                                {blueOcean.topic_strengths.map((strength, index) => (
                                                    <div key={index} className="bg-muted p-3 rounded-lg">
                                                        <div className="flex items-center justify-between mb-1">
                                                            <span className="font-medium">{strength.topic.replace('_', ' ')}</span>
                                                            <div className="flex items-center gap-2">
                                                                <Badge
                                                                    variant={strength.gap_vs_zone > 0 ? 'default' : 'destructive'}
                                                                    className={strength.gap_vs_zone > 0 ? 'bg-green-600 hover:bg-green-700' : ''}
                                                                >
                                                                    {formatGap(strength.gap_vs_zone)}
                                                                </Badge>
                                                                <span className="text-xs text-muted-foreground">
                                                                    {strength.n_reviews_topic} reviews
                                                                </span>
                                                            </div>
                                                        </div>
                                                        {strength.explanation && (
                                                            <p className="text-sm text-muted-foreground">{strength.explanation}</p>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        ) : (
                                            <p className="text-muted-foreground text-sm">No strong topic differentiators detected (yet).</p>
                                        )}
                                    </div>
                                </CardContent>
                            </Card>
                        )}
                    </>
                )}
            </div>
        </ScrollArea>
    );
}
