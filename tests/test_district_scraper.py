import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scrapers.district import DistrictScraper

SAMPLE_DISTRICT_CONFIG = {
    "id": "dist_howrah",
    "name": "Howrah",
    "domain": "howrah.gov.in",
    "is_nic_legacy": False,
    "blocks": [],
    "sdos": [],
    "selector_override": None,
}

NIC_DISTRICT_CONFIG = {
    "id": "dist_purbabarddhaman",
    "name": "Purba Bardhaman",
    "domain": "purbabardhaman.nic.in",
    "is_nic_legacy": True,
    "blocks": [],
    "sdos": [],
    "selector_override": None,
}

SAMPLE_HTML_VIEWS_ROW = """
<html><body>
<div class="views-row">
  <span class="date">12/05/2026</span>
  <a href="/sites/default/files/job.pdf">Group D Recruitment Notice</a>
</div>
<div class="views-row">
  <a href="/sites/default/files/job2.pdf">LDC Vacancy</a>
</div>
</body></html>
"""

SAMPLE_HTML_PDF_FALLBACK = """
<html><body>
<p>Recruitment Notice:</p>
<a href="/notice/recruitment_2026.pdf">Download Recruitment Notification</a>
</body></html>
"""

SAMPLE_HTML_NO_MATCH = """
<html><body><p>No notices available at this time.</p></body></html>
"""


@pytest.mark.asyncio
async def test_views_row_selector_matches():
    scraper = DistrictScraper(SAMPLE_DISTRICT_CONFIG)
    with patch.object(scraper, "fetch", AsyncMock(return_value=SAMPLE_HTML_VIEWS_ROW)):
        results = await scraper.scrape()
    assert len(results) >= 1
    assert any("Recruitment" in r["post_name"] or "LDC" in r["post_name"] for r in results)


@pytest.mark.asyncio
async def test_pdf_link_fallback_used():
    scraper = DistrictScraper(SAMPLE_DISTRICT_CONFIG)
    with patch.object(scraper, "fetch", AsyncMock(return_value=SAMPLE_HTML_PDF_FALLBACK)):
        results = await scraper.scrape()
    assert len(results) >= 1
    assert any(".pdf" in (r.get("pdf_url") or "") for r in results)


@pytest.mark.asyncio
async def test_returns_empty_on_no_content():
    scraper = DistrictScraper(SAMPLE_DISTRICT_CONFIG)
    with patch.object(scraper, "fetch", AsyncMock(return_value=SAMPLE_HTML_NO_MATCH)):
        results = await scraper.scrape()
    assert results == []


@pytest.mark.asyncio
async def test_nic_legacy_uses_verify_false():
    scraper = DistrictScraper(NIC_DISTRICT_CONFIG)
    fetch_calls = []

    async def capture_fetch(url, verify_ssl=True):
        fetch_calls.append({"url": url, "verify_ssl": verify_ssl})
        return SAMPLE_HTML_VIEWS_ROW

    with patch.object(scraper, "fetch", side_effect=capture_fetch):
        await scraper.scrape()

    assert fetch_calls, "fetch must have been called"
    assert fetch_calls[0]["verify_ssl"] is False


@pytest.mark.asyncio
async def test_district_field_populated():
    scraper = DistrictScraper(SAMPLE_DISTRICT_CONFIG)
    with patch.object(scraper, "fetch", AsyncMock(return_value=SAMPLE_HTML_VIEWS_ROW)):
        results = await scraper.scrape()
    for r in results:
        assert r["district"] == "Howrah"


@pytest.mark.asyncio
async def test_contractual_title_marked_non_permanent():
    html = """
    <html><body>
    <div class="views-row">
      <a href="/notice/consolidated.pdf">Engagement on Consolidated Pay basis</a>
    </div>
    </body></html>
    """
    scraper = DistrictScraper(SAMPLE_DISTRICT_CONFIG)
    with patch.object(scraper, "fetch", AsyncMock(return_value=html)):
        results = await scraper.scrape()
    assert len(results) >= 1
    assert results[0]["is_permanent_hint"] is False
