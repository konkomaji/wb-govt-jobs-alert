import asyncio
import hashlib
import random
from abc import ABC, abstractmethod

import httpx
from rich.console import Console

console = Console()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
]


class SourceNotFoundError(Exception):
    """Raised when a source returns HTTP 404 — skip without retry."""


class BaseScraper(ABC):
    DELAY_MIN = 3
    DELAY_MAX = 6
    MAX_RETRIES = 3

    @abstractmethod
    async def scrape(self) -> list[dict]:
        """Each subclass implements its own scraping logic."""

    async def fetch(self, url: str, verify_ssl: bool = True) -> str:
        """Fetch URL text with retry/backoff/rate-limit handling."""
        last_err = None
        for attempt in range(self.MAX_RETRIES):
            await asyncio.sleep(random.uniform(self.DELAY_MIN, self.DELAY_MAX))
            ua = random.choice(USER_AGENTS)
            try:
                async with httpx.AsyncClient(
                    verify=verify_ssl,
                    follow_redirects=True,
                    timeout=30,
                    headers={"User-Agent": ua},
                ) as client:
                    resp = await client.get(url)
                    if resp.status_code == 404:
                        raise SourceNotFoundError(f"404 at {url}")
                    if resp.status_code == 429:
                        self.log(f"Rate-limited at {url}, waiting 30s", "warn")
                        await asyncio.sleep(30)
                        continue
                    if resp.status_code == 503:
                        self.log(f"503 at {url}, retry {attempt+1}", "warn")
                        await asyncio.sleep(2 ** attempt)
                        continue
                    resp.raise_for_status()
                    return resp.text
            except httpx.ConnectError as e:
                last_err = e
                await asyncio.sleep(2 ** attempt)
            except httpx.SSLError:
                if verify_ssl:
                    self.log(f"SSL error at {url}, retrying without verify", "warn")
                    return await self.fetch(url, verify_ssl=False)
                last_err = Exception(f"SSL error at {url}")
                break
            except SourceNotFoundError:
                raise
            except Exception as e:
                last_err = e
                await asyncio.sleep(2 ** attempt)
        raise last_err or Exception(f"Failed to fetch {url}")

    async def fetch_bytes(self, url: str) -> bytes | None:
        """Fetch raw bytes for PDF download; returns None if file > 8 MB."""
        await asyncio.sleep(random.uniform(self.DELAY_MIN, self.DELAY_MAX))
        ua = random.choice(USER_AGENTS)
        async with httpx.AsyncClient(
            follow_redirects=True, timeout=60, headers={"User-Agent": ua}
        ) as client:
            async with client.stream("GET", url) as resp:
                content_length = int(resp.headers.get("content-length", 0))
                if content_length > 8 * 1024 * 1024:
                    self.log(f"Skipping large PDF ({content_length} bytes): {url}", "warn")
                    return None
                chunks = []
                async for chunk in resp.aiter_bytes():
                    chunks.append(chunk)
                    if sum(len(c) for c in chunks) > 8 * 1024 * 1024:
                        self.log(f"PDF exceeds 8 MB mid-stream, skipping: {url}", "warn")
                        return None
                return b"".join(chunks)

    def make_hash(self, source_url: str, notification_no: str, post_name: str) -> str:
        """SHA256 of pipe-joined key fields — used for dedup."""
        raw = f"{source_url}|{notification_no or ''}|{post_name}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def log(self, msg: str, level: str = "info"):
        """Rich-formatted log. Levels: info, warn, error."""
        styles = {"info": "white", "warn": "yellow", "error": "bold red"}
        style = styles.get(level, "white")
        console.print(f"[{style}][{self.__class__.__name__}] {msg}[/{style}]")
