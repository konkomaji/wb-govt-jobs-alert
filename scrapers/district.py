from bs4 import BeautifulSoup

from scrapers.base import BaseScraper, SourceNotFoundError


class DistrictScraper(BaseScraper):
    """Generic scraper for WB district portals (DM/BDO/SDO offices)."""

    LAYER = "district"

    FALLBACK_SELECTORS = [
        "div.views-row",
        "div.field-content li",
        "ul.recruitment-notices li",
        "table.views-table tbody tr",
        "div.view-content .views-row",
        "article",
        "li",
    ]

    def __init__(self, config: dict):
        self.config = config
        self.SOURCE_ID = config["id"]
        self.SOURCE_NAME = config["name"]
        self.DOMAIN = config["domain"]
        self.SOURCE_URL = f"https://{self.DOMAIN}/notice_category/recruitment/"
        self.IS_NIC = config.get("is_nic_legacy", False)
        self.selector_override = config.get("selector_override")

    async def scrape(self) -> list[dict]:
        """Fetch district recruitment page, try multiple selectors, fallback to PDF links."""
        try:
            html = await self.fetch(self.SOURCE_URL, verify_ssl=not self.IS_NIC)
        except SourceNotFoundError:
            self.log(f"{self.SOURCE_NAME}: URL returned 404 — needs update", "error")
            return []
        except Exception as e:
            self.log(f"{self.SOURCE_NAME}: fetch error: {e}", "error")
            return []

        soup = BeautifulSoup(html, "lxml")
        items = []

        if self.selector_override:
            items = soup.select(self.selector_override)
        else:
            for selector in self.FALLBACK_SELECTORS:
                found = soup.select(selector)
                if found:
                    items = found
                    break

        if not items:
            items = soup.find_all("a", href=lambda h: h and h.endswith(".pdf"))

        results = []
        for item in items:
            if item.name == "a":
                href = item.get("href", "")
                title = item.get_text(strip=True)
                parent = item.parent
                date_text = None
                if parent:
                    sib = parent.find(string=lambda t: t and any(
                        m in t.lower() for m in ["jan", "feb", "mar", "apr", "may", "jun",
                                                   "jul", "aug", "sep", "oct", "nov", "dec", "/20"]
                    ))
                    date_text = sib.strip() if sib else None
            else:
                a_tag = item.find("a", href=lambda h: h and ".pdf" in h.lower())
                if not a_tag:
                    title = item.get_text(strip=True)
                    href = ""
                else:
                    href = a_tag.get("href", "")
                    title = a_tag.get_text(strip=True) or item.get_text(strip=True)
                date_el = item.find(class_=lambda c: c and "date" in c.lower())
                date_text = date_el.get_text(strip=True) if date_el else None

            if not title:
                continue
            if href and not href.startswith("http"):
                href = f"https://{self.DOMAIN}{href}"

            contractual_kw = [
                "consolidated pay", "contractual", "ad-hoc", "daily wage",
                "work charge", "muster roll", "honorarium", "stipend",
            ]
            title_lower = title.lower()
            is_permanent_hint = not any(kw in title_lower for kw in contractual_kw)

            results.append({
                "source_id": self.SOURCE_ID,
                "source_name": self.SOURCE_NAME,
                "source_url": self.SOURCE_URL,
                "layer": self.LAYER,
                "district": self.config.get("name"),
                "post_name": title,
                "pdf_url": href or None,
                "published_date": date_text,
                "raw_html": str(item),
                "multi_post_pdf": False,
                "is_permanent_hint": is_permanent_hint,
            })

        self.log(f"{self.SOURCE_NAME}: found {len(results)} notices")
        return results
