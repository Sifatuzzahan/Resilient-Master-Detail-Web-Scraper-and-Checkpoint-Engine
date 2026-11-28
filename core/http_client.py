"""HTTP client with realistic headers, jitter sleep and exponential backoff."""
import logging
import random
import time

import requests
from bs4 import BeautifulSoup

from . import config

log = logging.getLogger(__name__)

RETRY_STATUS = {429, 500, 502, 503, 504}


class FetchError(Exception):
    """Raised when a URL could not be fetched after all retries."""


class _RetryableStatus(requests.RequestException):
    """Internal: a response with a status code that deserves a retry."""


class HttpClient:
    def __init__(self, max_retries=config.MAX_RETRIES, min_delay=config.MIN_DELAY,
                 max_delay=config.MAX_DELAY, backoff_base=config.BACKOFF_BASE,
                 timeout=config.TIMEOUT):
        self.max_retries = max_retries
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.backoff_base = backoff_base
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(config.HEADERS)

    def _jitter_sleep(self):
        """Randomised polite delay (1.0 - 2.5 s) before every request."""
        time.sleep(random.uniform(self.min_delay, self.max_delay))

    def _backoff_delay(self, attempt, retry_after=None):
        """Exponential backoff: base * 2^attempt (+ jitter). Honors Retry-After."""
        delay = self.backoff_base * (2 ** attempt) + random.uniform(0, 0.5)
        if retry_after is not None:
            delay = max(delay, min(retry_after, 60))
        return delay

    def get(self, url, referer=None):
        """GET with jitter + exponential backoff. Returns requests.Response."""
        headers = {"Referer": referer} if referer else {}
        last_error = None
        for attempt in range(self.max_retries + 1):
            self._jitter_sleep()
            retry_after = None
            try:
                resp = self.session.get(url, headers=headers, timeout=self.timeout)
                if resp.status_code in RETRY_STATUS:
                    ra = resp.headers.get("Retry-After", "")
                    retry_after = float(ra) if ra.isdigit() else None
                    raise _RetryableStatus(f"HTTP {resp.status_code}")
                resp.raise_for_status()  # other 4xx -> permanent failure
                return resp
            except _RetryableStatus as exc:
                last_error = exc
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = exc
            except requests.HTTPError as exc:  # 404, 403 ... not worth retrying
                raise FetchError(f"{url}: permanent error {exc}") from exc
            except requests.RequestException as exc:
                last_error = exc

            if attempt < self.max_retries:
                wait = self._backoff_delay(attempt, retry_after)
                log.warning("Attempt %d/%d failed for %s (%s). Retrying in %.1fs",
                            attempt + 1, self.max_retries + 1, url, last_error, wait)
                time.sleep(wait)

        raise FetchError(f"{url}: failed after {self.max_retries} retries ({last_error})")

    def get_soup(self, url, referer=None):
        resp = self.get(url, referer)
        # pass raw bytes so BeautifulSoup detects UTF-8 itself (avoids "Â£")
        return BeautifulSoup(resp.content, "html.parser")
