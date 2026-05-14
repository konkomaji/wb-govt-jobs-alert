from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, SourceNotFoundError


class MscwbScraper(BaseScraper):
    """httpx scraper for MSCWB employment notices."""

    SOURCE_ID = "mscwb"
    SOURCE_NAME = "MSCWB"
    SOURCE_URL = "https://mscwb.org/home/emp_notice"
    LAYER = "board"

    SELECTORS = [
        "div.entry-content li",
        "div.post-content li",
        "article li",
        "ul li a",
        "table tr",
    ]

    async def scrape(self) -> list[dict]:
        """Fetch MSCWB recruitment page and extract notice items."""
        try:
            html = await self.fetch(self.SOURCE_URL)
        except SourceNotFoundError:
            self.log("MSCWB URL returned 404", "error")
            return []
        except Exception as e:
            self.log(f"MSCWB fetch error: {e}", "error")
            return []

        soup = BeautifulSoup(html, "lxml")
        items = []

        for selector in self.SELECTORS:
            found = soup.select(selector)
            if found:
                items = found
                break

        results = []
        for item in items:
            a_tag = item.find("a", href=lambda h: h and ".pdf" in h.lower())
            if not a_tag:
                continue
            href = a_tag.get("href", "")
            if not href.startswith("http"):
                href = f"https://mscwb.org{href}"
            title = a_tag.get_text(strip=True) or item.get_text(strip=True)
            if not title:
                continue
            results.append({
                "source_id": self.SOURCE_ID,
                "source_name": self.SOURCE_NAME,
                "source_url": self.SOURCE_URL,
                "layer": self.LAYER,
                "post_name": title,
                "pdf_url": href,
                "published_date": None,
                "raw_html": str(item),
                "multi_post_pdf": False,
            })

        self.log(f"MSCWB: found {len(results)} notices")
        return results
