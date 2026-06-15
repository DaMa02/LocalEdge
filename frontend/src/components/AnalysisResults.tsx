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
import { Button } from '@/components/ui/button';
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

    // Filter topic gaps: only show topics with at least 1 review
    const filteredTopicGaps = analysisResult?.topic_gaps?.filter(
        gap => gap.n_reviews_topic && gap.n_reviews_topic > 0
    ) || [];

    // Check if blue ocean has actual content
    const hasServiceOpportunities = blueOcean?.service_opportunities && blueOcean.service_opportunities.length > 0;
    const hasDietaryOpportunities = blueOcean?.dietary_opportunities && blueOcean.dietary_opportunities.length > 0;
    const hasTopicStrengths = blueOcean?.topic_strengths && blueOcean.topic_strengths.length > 0;
    const hasPricePositioning = blueOcean?.price_positioning;
    const hasBlueOceanContent = hasServiceOpportunities || hasDietaryOpportunities || hasTopicStrengths || hasPricePositioning;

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
                            {businessReviews !== null && businessReviews !== undefined && (
                                <span>{businessReviews.toLocaleString()} reviews</span>
                            )}
                            {businessPrice && (
                                <span>{formatPriceLevel(businessPrice)}</span>
                            )}
                        </div>
                    </CardContent>
                </Card>

                {analysisResult && (
                    <>
                        {/* AI Report - Main content */}
                        <Card className="border-2 border-primary/20">
                            <CardHeader className="bg-primary/5">
                                <div className="flex items-center justify-between gap-2">
                                    <CardTitle className="text-lg flex items-center gap-2">
                                        <span>🤖</span> AI Analysis Report
                                    </CardTitle>
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        className="no-print"
                                        onClick={() => window.print()}
                                    >
                                        Export PDF
                                    </Button>
                                </div>
                                {analysisResult.ai_model && analysisResult.ai_model !== 'none' && (
                                    <p className="text-xs text-muted-foreground mt-1">
                                        Generated by <span className="font-medium">{analysisResult.ai_model}</span>
                                        {analysisResult.ai_provider ? ` · via ${analysisResult.ai_provider}` : ''}
                                    </p>
                                )}
                            </CardHeader>
                            <CardContent className="pt-6">
                                <div className="prose prose-sm max-w-none dark:prose-invert
                                    prose-headings:text-foreground prose-headings:font-bold prose-headings:mb-4
                                    prose-h1:text-2xl prose-h1:text-primary prose-h1:border-b prose-h1:pb-2 prose-h1:mt-8 prose-h1:first:mt-0
                                    prose-h2:text-xl prose-h2:text-foreground/90 prose-h2:mt-6
                                    prose-h3:text-lg prose-h3:font-semibold
                                    prose-p:text-foreground/90 prose-p:leading-7 prose-p:mb-4
                                    prose-li:text-foreground/90 prose-li:my-1
                                    prose-strong:text-foreground prose-strong:font-bold
                                    prose-table:w-full prose-table:my-6 prose-table:border-collapse
                                    prose-thead:bg-muted/50
                                    prose-th:text-primary prose-th:font-bold prose-th:p-3 prose-th:text-left prose-th:border prose-th:border-border
                                    prose-td:p-3 prose-td:border prose-td:border-border
                                    prose-hr:my-8 prose-hr:border-border">
                                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                        {analysisResult.ai_report}
                                    </ReactMarkdown>
                                </div>
                            </CardContent>
                        </Card>

                        {/* Zone Summary */}
                        <Card>
                            <CardHeader>
                                <CardTitle className="text-lg">📊 Zone Overview</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="grid grid-cols-3 gap-4">
                                    <div className="text-center p-4 bg-muted rounded-lg">
                                        <p className="text-2xl font-bold text-primary">
                                            {analysisResult.zone_summary.n_places || 0}
                                        </p>
                                        <p className="text-sm text-muted-foreground">Competitors</p>
                                    </div>
                                    <div className="text-center p-4 bg-muted rounded-lg">
                                        <p className="text-2xl font-bold">
                                            ⭐ {analysisResult.zone_summary.avg_rating?.toFixed(1) || 'N/A'}
                                        </p>
                                        <p className="text-sm text-muted-foreground">Zone Avg Rating</p>
                                    </div>
                                    <div className="text-center p-4 bg-muted rounded-lg">
                                        <p className="text-2xl font-bold">
                                            {analysisResult.zone_summary.total_reviews?.toLocaleString() || 'N/A'}
                                        </p>
                                        <p className="text-sm text-muted-foreground">Total Reviews</p>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* Topic Gaps - Only show if there are topics with reviews */}
                        {filteredTopicGaps.length > 0 && (
                            <Card>
                                <CardHeader>
                                    <CardTitle className="text-lg">📈 Topic Performance</CardTitle>
                                    <p className="text-sm text-muted-foreground">Your ratings vs zone average by topic</p>
                                </CardHeader>
                                <CardContent>
                                    <Table>
                                        <TableHeader>
                                            <TableRow>
                                                <TableHead>Topic</TableHead>
                                                <TableHead className="text-center">Your Rating</TableHead>
                                                <TableHead className="text-center">Zone Avg</TableHead>
                                                <TableHead className="text-center">Gap</TableHead>
                                                <TableHead className="text-center">Evidence</TableHead>
                                            </TableRow>
                                        </TableHeader>
                                        <TableBody>
                                            {filteredTopicGaps.map((gap, index) => {
                                                const topicName = gap.topic ?? 'N/A';
                                                const gapValue = gap.gap_vs_zone ?? 0;
                                                const confidence = gap.topic_confidence || 'low';

                                                return (
                                                    <TableRow key={index}>
                                                        <TableCell className="font-medium capitalize">
                                                            {topicName.replace('_', ' ')}
                                                        </TableCell>
                                                        <TableCell className="text-center">
                                                            {gap.avg_rating_topic?.toFixed(1) || 'N/A'}
                                                        </TableCell>
                                                        <TableCell className="text-center text-muted-foreground">
                                                            {gap.zone_avg_rating_topic?.toFixed(1) || 'N/A'}
                                                        </TableCell>
                                                        <TableCell className="text-center">
                                                            <Badge
                                                                variant={gapValue >= 0 ? 'default' : 'destructive'}
                                                                className={gapValue >= 0 ? 'bg-green-600 hover:bg-green-700' : ''}
                                                            >
                                                                {formatGap(gapValue)}
                                                            </Badge>
                                                        </TableCell>
                                                        <TableCell className="text-center">
                                                            <Badge variant="outline" className="text-xs">
                                                                {gap.n_reviews_topic} reviews ({confidence})
                                                            </Badge>
                                                        </TableCell>
                                                    </TableRow>
                                                );
                                            })}
                                        </TableBody>
                                    </Table>
                                    <p className="text-xs text-muted-foreground mt-3">
                                        &ldquo;reviews&rdquo; here counts the review texts analyzed per topic — Google returns up to ~5 per place, so this is a sample, not the business&apos;s total rating count.
                                    </p>
                                </CardContent>
                            </Card>
                        )}

                        {/* Blue Ocean Opportunities - Only show sections with content */}
                        {hasBlueOceanContent && (
                            <Card>
                                <CardHeader>
                                    <CardTitle className="text-lg">🌊 Opportunities</CardTitle>
                                </CardHeader>
                                <CardContent className="space-y-6">
                                    {/* Price Positioning */}
                                    {hasPricePositioning && (
                                        <div>
                                            <h4 className="font-semibold mb-2">💰 Price Positioning</h4>
                                            <div className="bg-muted p-4 rounded-lg">
                                                <Badge className="mb-2" variant="secondary">
                                                    {blueOcean.price_positioning?.position?.replace(/_/g, ' ') || 'Unknown'}
                                                </Badge>
                                                <p className="text-sm text-muted-foreground">
                                                    Zone average price level: {blueOcean.price_positioning?.zone_avg_price_level_numeric?.toFixed(1) || 'N/A'}
                                                </p>
                                            </div>
                                        </div>
                                    )}

                                    {hasPricePositioning && (hasServiceOpportunities || hasDietaryOpportunities || hasTopicStrengths) && <Separator />}

                                    {/* Service Opportunities */}
                                    {hasServiceOpportunities && (
                                        <div>
                                            <h4 className="font-semibold mb-2">🛎️ Service Opportunities</h4>
                                            <div className="space-y-2">
                                                {blueOcean.service_opportunities?.map((opp, index) => (
                                                    <div key={index} className="bg-muted p-3 rounded-lg flex items-center justify-between">
                                                        <div className="flex items-center gap-2">
                                                            <span className="font-medium">{opp.label}</span>
                                                            <Badge variant={opp.target_has ? 'default' : 'outline'} className="text-xs">
                                                                {opp.target_has ? '✓ You have this' : 'Opportunity'}
                                                            </Badge>
                                                        </div>
                                                        <Badge variant="secondary" className="text-xs">
                                                            {formatPercent(opp.zone_share)} of competitors
                                                        </Badge>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    )}

                                    {hasServiceOpportunities && (hasDietaryOpportunities || hasTopicStrengths) && <Separator />}

                                    {/* Dietary Opportunities */}
                                    {hasDietaryOpportunities && (
                                        <div>
                                            <h4 className="font-semibold mb-2">🥗 Dietary Opportunities</h4>
                                            <div className="space-y-2">
                                                {blueOcean.dietary_opportunities?.map((opp, index) => (
                                                    <div key={index} className="bg-muted p-3 rounded-lg">
                                                        <div className="flex items-center justify-between gap-2">
                                                            <div className="flex items-center gap-2">
                                                                <span className="font-medium capitalize">{opp.feature || 'Dietary'}</span>
                                                                <Badge variant={opp.target_has ? 'default' : 'outline'} className="text-xs">
                                                                    {opp.target_has ? '✓ You offer this' : 'Opportunity'}
                                                                </Badge>
                                                            </div>
                                                            {typeof opp.zone_share === 'number' && (
                                                                <Badge variant="secondary" className="text-xs">
                                                                    {formatPercent(opp.zone_share)} of competitors
                                                                </Badge>
                                                            )}
                                                        </div>
                                                        {opp.explanation && (
                                                            <p className="text-sm text-muted-foreground mt-2">{opp.explanation}</p>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    )}

                                    {hasDietaryOpportunities && hasTopicStrengths && <Separator />}

                                    {/* Topic Strengths */}
                                    {hasTopicStrengths && (
                                        <div>
                                            <h4 className="font-semibold mb-2">💪 Topic Strengths</h4>
                                            <div className="space-y-2">
                                                {blueOcean.topic_strengths?.map((strength, index) => (
                                                    <div key={index} className="bg-green-500/10 border border-green-500/20 p-3 rounded-lg flex items-center justify-between">
                                                        <span className="font-medium capitalize">{strength.topic.replace('_', ' ')}</span>
                                                        <div className="flex items-center gap-2">
                                                            <Badge className="bg-green-600">
                                                                {formatGap(strength.gap_vs_zone)} vs zone
                                                            </Badge>
                                                            <span className="text-xs text-muted-foreground">
                                                                {strength.n_reviews_topic} reviews
                                                            </span>
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    )}
                                </CardContent>
                            </Card>
                        )}

                        {/* Sample Reviews */}
                        {analysisResult.sample_reviews && analysisResult.sample_reviews.length > 0 && (
                            <Card>
                                <CardHeader>
                                    <CardTitle className="text-lg">💬 Sample Reviews</CardTitle>
                                </CardHeader>
                                <CardContent>
                                    <div className="space-y-4">
                                        {analysisResult.sample_reviews.slice(0, 5).map((review, index) => (
                                            <div key={index}>
                                                <div className="flex items-center gap-2 mb-1">
                                                    <Badge variant={review.rating >= 4 ? 'default' : review.rating >= 3 ? 'secondary' : 'destructive'}>
                                                        ⭐ {review.rating}
                                                    </Badge>
                                                    {review.author_name && (
                                                        <span className="text-sm text-muted-foreground">
                                                            {review.author_name}
                                                        </span>
                                                    )}
                                                </div>
                                                <p className="text-sm line-clamp-3">{review.text}</p>
                                                {index < Math.min(analysisResult.sample_reviews.length, 5) - 1 && (
                                                    <Separator className="mt-4" />
                                                )}
                                            </div>
                                        ))}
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
