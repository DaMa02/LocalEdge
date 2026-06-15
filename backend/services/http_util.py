"""
Shared HTTP helper: request with exponential backoff on transient failures.

Used by both the LLM gateway and the Google Places integration so retry
behaviour is consistent across the backend.
"""

import asyncio
import httpx


# Rate-limit + transient server errors worth retrying.
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
DEFAULT_MAX_ATTEMPTS = 3


async def request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    retryable_status: set[int] = RETRYABLE_STATUS,
    **kwargs,
) -> httpx.Response:
    """
    Issue an HTTP request, retrying with exponential backoff (1s, 2s, 4s, ...)
    on rate-limits and transient server errors. Re-raises the last error if all
    attempts fail.
    """
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = await client.request(method, url, **kwargs)
        except httpx.TransportError as exc:
            # Network-level blip: retry with backoff.
            last_exc = exc
            if attempt < max_attempts - 1:
                await asyncio.sleep(2 ** attempt)
                continue
            raise

        if response.status_code in retryable_status:
            # Rate-limit / transient server error: retry with backoff.
            last_exc = httpx.HTTPStatusError(
                f"retryable status {response.status_code}",
                request=response.request,
                response=response,
            )
            if attempt < max_attempts - 1:
                await asyncio.sleep(2 ** attempt)
                continue
            raise last_exc

        # Any other status (success or a permanent 4xx/5xx) -> do not retry.
        # raise_for_status() lets permanent errors propagate immediately.
        response.raise_for_status()
        return response

    assert last_exc is not None
    raise last_exc
