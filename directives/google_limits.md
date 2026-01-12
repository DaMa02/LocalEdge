# Google API Limits and Constraints

This directive documents known constraints, rate limits, and best practices for Google API usage in LocalEdge.

---

## Google Places API (New)

### Rate Limits

| Endpoint | Default QPM | Notes |
|----------|-------------|-------|
| searchNearby | 6000 | Per project |
| Place Details | 6000 | Per project |

### Quotas

- **Free tier**: $200/month credit
- **searchNearby**: $0.032 per request
- **Place Details**: $0.017 per request (basic fields)
- **Reviews field**: Additional cost per place

### Response Limits

- **Max results per search**: 20 (use pagination for more)
- **Reviews per place**: Up to 5 (most relevant)
- **Review text length**: May be truncated

---

## Google Maps JavaScript API

### Rate Limits

- **Map loads**: 28,000/month free
- **Places Autocomplete**: Charged per character + selection

### Best Practices

1. Load API asynchronously
2. Use field masks to minimize costs
3. Cache results when possible

---

## Gemini API

### Rate Limits

- **gemini-1.5-flash**: 60 RPM free tier
- **Token limits**: ~1M input, 8192 output

### Cost Optimization

- Use `flash` model for faster, cheaper responses
- Keep prompts concise
- Limit max output tokens

---

## Known Issues

### Places API (New)

1. **Some fields may be null**: Always handle missing data
   - Display: "Unknown (not provided by Google for this place)"

2. **Reviews not available for all places**
   - Some places have 0 reviews returned even with ratings

3. **Price level inconsistency**
   - Not all places have price_level set

### Timeouts

- Set 30s timeout for place details
- Set 60s timeout for Gemini generation

---

## Error Handling

| Error Code | Meaning | Action |
|------------|---------|--------|
| 400 | Invalid request | Check parameters |
| 403 | API key invalid/disabled | Verify key in GCP console |
| 429 | Rate limit exceeded | Implement backoff |
| 500 | Google internal error | Retry with backoff |

---

## Learned Constraints

_Update this section as you discover new constraints:_

1. Google Places API (New) limits reviews to 5 per place - use Outscraper for more
2. Outscraper free tier: 500 reviews/month, then $3/1000 reviews
3. Outscraper supports sorting by: newest, highest_rating, lowest_rating
4. Gemini model `gemini-1.5-flash` deprecated - use `gemini-2.0-flash`

---

## Outscraper API

### Free Tier
- 500 reviews/month

### Pricing
- $3 per 1,000 reviews (after free tier)

### Endpoints Used
- `GET /maps/reviews-v3` - Fetch reviews with sorting

### Sort Options
| Sort | Description |
|------|-------------|
| newest | Most recent reviews |
| highest_rating | 5-star reviews first |
| lowest_rating | 1-star reviews first (find issues) |
| relevant | Default Google relevance |

### Best Practices
1. Use `fetch_reviews_diverse()` to get mix of ratings
2. Only fetch for target place to save quota
3. Fallback to Google Places API if Outscraper unavailable
