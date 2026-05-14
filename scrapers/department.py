from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, SourceNotFoundError


class DeptScraper(BaseScraper):
    """Generic scraper for WB state department recruitment pages."""

    LAYER = "department"

    PDF_SELECTORS = [
        "div.notice-area a[href$='.pdf']",
        "table tr td a[href$='.pdf']",
        "ul li a[href$='.pdf']",
        "a[href*='recruit'][href$='.pdf']",
        "a[href*='advt'][href$='.pdf']",
        "a[href$='.pdf']",
    ]

    def __init__(self, config: dict):
        self.config = config
        self.SOURCE_ID = config["id"]
        self.SOURCE_NAME = config["name"]
        self.SOURCE_URL = config["url"]
        self.LAYER = config.get("layer", "department")

    async def scrape(self) -> list[dict]:
        """Fetch department recruitment page; try CSS selectors then fallback to all PDFs."""
        try:
            html = await self.fetch(self.SOURCE_URL)
        except SourceNotFoundError:
            self.log(f"URL needs update for {self.SOURCE_ID}", "error")
            return []
        except Exception as e:
            self.log(f"{self.SOURCE_NAME}: fetch error: {e}", "error")
            return []

        soup = BeautifulSoup(html, "lxml")
        notice_selector = self.config.get("notice_selector")

        if notice_selector:
            links = soup.select(notice_selector)
        else:
            links = []
            for sel in self.PDF_SELECTORS:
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
            })

        self.log(f"{self.SOURCE_NAME}: found {len(results)} notices")
        return results
