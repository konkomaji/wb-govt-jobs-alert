from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, SourceNotFoundError


class WbprmsScraper(BaseScraper):
    """httpx scraper for WBPRMS panchayat recruitment notices."""

    SOURCE_ID = "wbprms"
    SOURCE_NAME = "WBPRMS"
    SOURCE_URL = "https://wbprms.in/notice/notice"
    LAYER = "panchayat"

    SELECTORS = [
        "div.notice-board-item",
        "table.notice-table tr",
        "ul.notice-list li",
        "div.views-row",
        "table tr",
        "ul li",
    ]

    async def scrape(self) -> list[dict]:
        """Fetch WBPRMS notice board and extract recruitment items."""
        try:
            html = await self.fetch(self.SOURCE_URL)
        except SourceNotFoundError:
            self.log("WBPRMS URL returned 404", "error")
            return []
        except Exception as e:
            self.log(f"WBPRMS fetch error: {e}", "error")
            return []

        soup = BeautifulSoup(html, "lxml")
        items = []

        for selector in self.SELECTORS:
            found = soup.select(selector)
            if found:
                items = found
                break

        if not items:
            items = soup.find_all("a", href=lambda h: h and ".pdf" in h.lower())

        results = []
        for item in items:
            if item.name == "a":
                href = item.get("href", "")
                title = item.get_text(strip=True)
                date_text = None
            else:
                a_tag = item.find("a", href=lambda h: h and ".pdf" in h.lower())
                if not a_tag:
                    continue
                href = a_tag.get("href", "")
                title = a_tag.get_text(strip=True) or item.get_text(strip=True)
                date_el = item.find(class_=lambda c: c and "date" in c.lower())
                date_text = date_el.get_text(strip=True) if date_el else None

            if not href or not title:
                continue
            if not href.startswith("http"):
                href = f"https://wbprms.in{href}"

            results.append({
                "source_id": self.SOURCE_ID,
                "source_name": self.SOURCE_NAME,
                "source_url": self.SOURCE_URL,
                "layer": self.LAYER,
                "post_name": title,
                "pdf_url": href,
                "published_date": date_text,
                "raw_html": "",
                "multi_post_pdf": False,
            })

        self.log(f"WBPRMS: found {len(results)} notices")
        return results
