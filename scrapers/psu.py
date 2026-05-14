from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, SourceNotFoundError


class PSUScraper(BaseScraper):
    """Scraper for WB PSU career pages — httpx or Playwright based on config."""

    LAYER = "psu"

    HTTPX_SELECTORS = [
        ".career-item a[href$='.pdf']",
        ".job-listing a[href$='.pdf']",
        "table.careers a[href$='.pdf']",
        ".recruitment-item a[href$='.pdf']",
        "a[href$='.pdf']",
    ]

    CONTRACTUAL_KW = [
        "consolidated pay", "contractual", "ad-hoc", "daily wage",
        "work charge", "muster roll", "honorarium", "stipend",
    ]

    def __init__(self, config: dict):
        self.config = config
        self.SOURCE_ID = config["id"]
        self.SOURCE_NAME = config["name"]
        self.SOURCE_URL = config["url"]
        self.USE_PLAYWRIGHT = config.get("scraper") == "playwright"
        self.STATE_DIR = Path(f".playwright_state/{self.SOURCE_ID}")

    async def scrape_httpx(self) -> list[dict]:
        """Fetch PSU career page via httpx."""
        try:
            html = await self.fetch(self.SOURCE_URL)
        except SourceNotFoundError:
            self.log(f"URL needs update for {self.SOURCE_ID}", "error")
            return []
        except Exception as e:
            self.log(f"{self.SOURCE_NAME}: fetch error: {e}", "error")
            return []

        soup = BeautifulSoup(html, "lxml")
        links = []
        for sel in self.HTTPX_SELECTORS:
            found = soup.select(sel)
            if found:
                links = found
                break

        results = []
        for a in links:
            href = a.get("href", "")
            if not href:
                continue
            href = urljoin(self.SOURCE_URL, href)
            title = a.get_text(strip=True)
            if not title:
                parent = a.parent
                title = parent.get_text(strip=True) if parent else ""
            if not title:
                continue

            title_lower = title.lower()
            is_permanent_hint = not any(kw in title_lower for kw in self.CONTRACTUAL_KW)

            results.append({
                "source_id": self.SOURCE_ID,
                "source_name": self.SOURCE_NAME,
                "source_url": self.SOURCE_URL,
                "layer": self.LAYER,
                "district": None,
                "post_name": title,
                "pdf_url": href,
                "published_date": None,
                "raw_html": str(a),
                "multi_post_pdf": False,
                "is_permanent_hint": is_permanent_hint,
            })
        return results

    async def scrape_playwright(self) -> list[dict]:
        """Fetch PSU career page via headless Playwright."""
        from playwright.async_api import async_playwright

        self.STATE_DIR.mkdir(parents=True, exist_ok=True)
        results = []

        async with async_playwright() as pw:
            browser = await pw.chromium.launch_persistent_context(
                str(self.STATE_DIR), headless=True
            )
            page = await browser.new_page()
            try:
                await page.goto(self.SOURCE_URL, wait_until="networkidle", timeout=30000)
                links = await page.query_selector_all("a[href$='.pdf']")
                for a in links:
                    href = await a.get_attribute("href")
                    if not href:
                        continue
                    href = urljoin(self.SOURCE_URL, href)
                    title = (await a.inner_text()).strip()
                    if not title:
                        parent = await a.evaluate_handle("el => el.parentElement")
                        title = (await parent.inner_text()).strip() if parent else ""
                    if not title:
                        continue

                    title_lower = title.lower()
                    is_permanent_hint = not any(kw in title_lower for kw in self.CONTRACTUAL_KW)
                    results.append({
                        "source_id": self.SOURCE_ID,
                        "source_name": self.SOURCE_NAME,
                        "source_url": self.SOURCE_URL,
                        "layer": self.LAYER,
                        "district": None,
                        "post_name": title,
                        "pdf_url": href,
                        "published_date": None,
                        "raw_html": "",
                        "multi_post_pdf": False,
                        "is_permanent_hint": is_permanent_hint,
                    })
            except Exception as e:
                self.log(f"{self.SOURCE_NAME} Playwright error: {e}", "error")
            finally:
                await browser.close()

        return results

    async def scrape(self) -> list[dict]:
        """Route to httpx or Playwright based on source config."""
        if self.USE_PLAYWRIGHT:
            results = await self.scrape_playwright()
        else:
            results = await self.scrape_httpx()
        self.log(f"{self.SOURCE_NAME}: found {len(results)} notices")
        return results
