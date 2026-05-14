import asyncio
from pathlib import Path

from scrapers.base import BaseScraper


class WBPSCScraper(BaseScraper):
    """Playwright scraper for WBPSC — site is JS-rendered."""

    SOURCE_ID = "wbpsc"
    SOURCE_NAME = "WBPSC"
    SOURCE_URL = "https://psc.wb.gov.in/notification_announcement.jsp"
    LAYER = "board"
    STATE_DIR = Path(".playwright_state/wbpsc")

    MULTI_POST_SIGNALS = ["various posts", "different posts", "miscellaneous services"]

    async def scrape(self) -> list[dict]:
        """Navigate WBPSC notice page, extract all recruitment notice rows."""
        from playwright.async_api import async_playwright

        self.STATE_DIR.mkdir(parents=True, exist_ok=True)
        results = []

        async with async_playwright() as pw:
            browser = await pw.chromium.launch_persistent_context(
                str(self.STATE_DIR),
                headless=True,
            )
            page = await browser.new_page()
            try:
                await page.goto(self.SOURCE_URL, timeout=30000)
                try:
                    await page.wait_for_selector("table", timeout=20000)
                except Exception:
                    self.log("Timeout waiting for table on WBPSC page", "error")
                    await browser.close()
                    return []

                rows = await page.query_selector_all("table tr")
                for row in rows:
                    cells = await row.query_selector_all("td")
                    if not cells:
                        continue

                    text_parts = []
                    pdf_link = None
                    date_text = None

                    for i, cell in enumerate(cells):
                        cell_text = (await cell.inner_text()).strip()
                        text_parts.append(cell_text)
                        a_tag = await cell.query_selector("a[href$='.pdf'], a[href*='.pdf']")
                        if a_tag and not pdf_link:
                            href = await a_tag.get_attribute("href")
                            if href:
                                pdf_link = href if href.startswith("http") else f"https://psc.wb.gov.in{href}"
                        if i == 0 and not date_text and cell_text:
                            date_text = cell_text

                    title = " | ".join(p for p in text_parts if p and not p.lower().endswith(".pdf"))
                    if not title:
                        continue

                    multi = any(sig in title.lower() for sig in self.MULTI_POST_SIGNALS)

                    results.append({
                        "source_id": self.SOURCE_ID,
                        "source_name": self.SOURCE_NAME,
                        "source_url": self.SOURCE_URL,
                        "layer": self.LAYER,
                        "post_name": title,
                        "pdf_url": pdf_link,
                        "published_date": date_text,
                        "raw_html": "",
                        "multi_post_pdf": multi,
                    })

            except Exception as e:
                self.log(f"Error scraping WBPSC: {e}", "error")
            finally:
                await browser.close()

        self.log(f"WBPSC: found {len(results)} notices")
        return results
