from urllib.parse import urljoin

from bs4 import BeautifulSoup
import yaml

from scrapers.base import BaseScraper, SourceNotFoundError


def _load_teaching_keywords() -> list[str]:
    try:
        with open("config/keywords.yaml") as f:
            kw = yaml.safe_load(f)
        return [k.lower() for k in kw.get("teaching_keywords", [])]
    except Exception:
        return ["professor", "lecturer", "faculty", "reader", "assistant professor"]


TEACHING_KW = _load_teaching_keywords()


class UniversityScraper(BaseScraper):
    """Scraper for WB university non-teaching recruitment pages."""

    LAYER = "university"

    def __init__(self, config: dict):
        self.config = config
        self.SOURCE_ID = config["id"]
        self.SOURCE_NAME = config["name"]
        self.SOURCE_URL = config["url"]

    def _is_teaching(self, title: str) -> bool:
        """Return True if the notice is for a teaching post (must be skipped)."""
        tl = title.lower()
        return any(kw in tl for kw in TEACHING_KW)

    async def scrape(self) -> list[dict]:
        """Fetch university page, extract non-teaching staff recruitment PDFs."""
        try:
            html = await self.fetch(self.SOURCE_URL)
        except SourceNotFoundError:
            self.log(f"URL needs update for {self.SOURCE_ID}", "error")
            return []
        except Exception as e:
            self.log(f"{self.SOURCE_NAME}: fetch error: {e}", "error")
            return []

        soup = BeautifulSoup(html, "lxml")
        all_links = soup.find_all("a", href=lambda h: h and ".pdf" in h.lower())

        results = []
        for a in all_links:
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

            if self._is_teaching(title):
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

        self.log(f"{self.SOURCE_NAME}: found {len(results)} non-teaching notices")
        return results
