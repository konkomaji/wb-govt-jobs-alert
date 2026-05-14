# 🏛️ WB Govt Jobs Alert

> **A personal, background scraper and alerting system for permanent West Bengal government job notifications — built because the official portals are scattered, slow, and never send alerts.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://python.org)
[![License](https://img.shields.io/badge/License-Personal%20Use-lightgrey)](LICENSE)
[![Sources](https://img.shields.io/badge/Sources-68%20Official%20Portals-green)]()
[![Built With](https://img.shields.io/badge/Built%20With-Claude%20AI-orange?logo=anthropic)](https://claude.ai)

---

## 📖 Why This Exists

West Bengal has **hundreds of permanent government job notifications** released every month across 68+ official portals — WBPSC, 23 district DM offices, 15 state departments, 16 PSUs, and 11 universities. The problem:

- **No central aggregator** — every department posts on its own website
- **No alerts** — you have to manually check each portal every day
- **Noise overload** — contractual and temporary posts pollute every listing
- **PDFs only** — most notifications are scanned PDFs with Bengali text, zero metadata
- **Offline applications missed** — many WB govt posts require postal applications, and digital-only trackers skip them entirely
- **NIC legacy domains** — several district portals still run on `.nic.in` with SSL issues that break standard scrapers

This tool solves all of it. It runs silently in the background, reads every portal, filters noise, extracts structured data from PDFs (including OCR for scanned ones), and fires a Telegram alert only when a job matches your actual profile.

---

## 👤 Who This Is For

This is a **personal tool**, not a product. It is built specifically for:

- West Bengal residents actively tracking permanent government (state cadre) jobs
- People who monitor multiple job categories simultaneously (clerical, technical, field posts)
- Candidates who want alerts on their phone without checking 68 websites daily
- Anyone who has missed a deadline because they only found out about a job 2 days before closing

If you are from WB and seriously tracking govt jobs — WBPSC, district offices, PSUs, universities — this tool is built for you.

---

## 🔑 Core Principles

| Principle | Why |
|-----------|-----|
| **Official sources only** | Zero aggregators. Every URL is a `.gov.in`, `.nic.in`, `.ac.in`, or verified PSU domain |
| **Permanent posts only** | Contractual filter auto-excludes: consolidated pay, daily wage, muster roll, ad-hoc, stipend, honorarium |
| **PDF-first parsing** | Notifications live in PDFs, not HTML. Both digital and scanned (OCR) PDFs are handled |
| **Profile matching** | Alerts fire only when a job matches your age, education, district, and category |
| **Offline jobs surfaced** | Apply-by-post jobs are explicitly flagged — these get missed most |
| **No cloud, no SaaS** | Runs on your own machine or server. Your data stays local in SQLite |

---

## 🗺️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        SCHEDULER (APScheduler)                  │
│  Board sources: every 6h  │  Districts: every 4h  │  Rest: 24h │
└────────────────────────────────────┬────────────────────────────┘
                                     │
              ┌──────────────────────▼──────────────────────┐
              │                  SCRAPERS                    │
              │                                              │
              │  WBPSCScraper    → Playwright (JS-rendered)  │
              │  MscwbScraper    → httpx + BeautifulSoup     │
              │  WbprmsScraper   → httpx + BeautifulSoup     │
              │  DistrictScraper → httpx, 4 fallback selectors│
              │  DeptScraper     → httpx, 6 PDF link selectors│
              │  PSUScraper      → httpx or Playwright        │
              │  UniversityScraper → httpx, teaching filter  │
              └──────────────────────┬──────────────────────┘
                                     │ raw dicts
              ┌──────────────────────▼──────────────────────┐
              │                  PARSERS                     │
              │                                              │
              │  pdfplumber → extract digital PDF text       │
              │  pytesseract → OCR for scanned PDFs (ben+eng)│
              │  pdf_text.py → extract all structured fields │
              │  multi_post.py → split 1 PDF into N posts    │
              │  normalizer.py → pipeline coordinator        │
              └──────────────────────┬──────────────────────┘
                                     │ normalized job dicts
              ┌──────────────────────▼──────────────────────┐
              │                  FILTERS                     │
              │                                              │
              │  contractual.py → hard exclude non-permanent │
              │  dedup.py → SHA256 hash + fuzzy match (≥88%) │
              │  eligibility.py → score against user profile │
              └──────────────────────┬──────────────────────┘
                                     │ scored matches
              ┌──────────────────────▼──────────────────────┐
              │                  DATABASE                    │
              │                                              │
              │  SQLite (WAL mode) — wb_govt_jobs.db              │
              │  Tables: jobs, scrape_log, job_changes,      │
              │          alerts_sent, pdf_cache               │
              └──────────────────────┬──────────────────────┘
                                     │ matched + new jobs
              ┌──────────────────────▼──────────────────────┐
              │                 NOTIFIER                     │
              │                                              │
              │  Telegram → formatted alert per job          │
              │  Email    → SMTP TLS fallback                 │
              │  Digest   → 9 AM daily summary (≤7 days left)│
              └─────────────────────────────────────────────┘
```

---

## 📡 Sources Monitored (68 Total)

### State Recruitment Boards
| ID | Organization | URL | Scraper |
|----|-------------|-----|---------|
| `wbpsc` | WBPSC — West Bengal Public Service Commission | psc.wb.gov.in | Playwright |
| `mscwb` | MSCWB — Municipal Service Commission | mscwb.org | httpx |
| `wbprms` | WBPRMS — Panchayat Recruitment | wbprms.in | httpx |

### All 23 District Portals
Every district portal scraped at: `https://[domain]/notice_category/recruitment/`

| District | Domain | NIC Legacy |
|----------|--------|-----------|
| Kolkata | kolkata.gov.in | No |
| North 24 Parganas | north24parganas.gov.in | No |
| South 24 Parganas | s24pgs.gov.in | No |
| Howrah | howrah.gov.in | No |
| Hooghly | hooghly.gov.in | No |
| Purba Bardhaman | purbabardhaman.nic.in | **Yes** |
| Paschim Bardhaman | paschimbardhaman.gov.in | No |
| Murshidabad | murshidabad.gov.in | No |
| Nadia | nadia.gov.in | No |
| Bankura | bankura.gov.in | No |
| Birbhum | birbhum.gov.in | No |
| Maldah | malda.gov.in | No |
| Jalpaiguri | jalpaiguri.gov.in | No |
| Darjeeling | darjeeling.gov.in | No |
| Alipurduar | alipurduar.gov.in | No |
| Cooch Behar | coochbehar.gov.in | No |
| Uttar Dinajpur | uttardinajpur.gov.in | No |
| Dakshin Dinajpur | ddinajpur.nic.in | **Yes** |
| Purulia | purulia.gov.in | No |
| Jhargram | jhargram.gov.in | No |
| Paschim Medinipur | paschimmedinipur.gov.in | No |
| Purba Medinipur | purbamedinipur.gov.in | No |
| Kalimpong | kalimpong.gov.in | No |

> NIC legacy domains use `verify=False` for SSL — these `.nic.in` portals have certificate issues but are still official government sites.

### State Departments
| ID | Department | Domain |
|----|-----------|--------|
| `food_wb` | Food & Supplies | food.wb.gov.in |
| `irrigation_wb` | Irrigation & Waterways | wbiwd.gov.in |
| `forest_wb` | WB Forest Department | westbengalforest.gov.in |
| `fisheries_wb` | Fisheries Department | wbfisheries.wb.gov.in |
| `ard_wb` | Animal Resources Dev | ard.wb.gov.in |
| `labour_wb` | Labour Department | wblabour.gov.in |
| `excise_wb` | Excise Directorate | excise.wb.gov.in |
| `cooperation_wb` | Co-operation Department | cooperation.wb.gov.in |
| `par_wb` | P&AR Dept (Secretariat) | par.wb.gov.in |
| `wbeit` | IT & Electronics | itewb.gov.in |
| `yss_wb` | Youth Services & Sports | sportsandyouth.wb.gov.in |
| `consumer_wb` | Consumer Affairs | wbconsumers.gov.in |
| `sundarban_wb` | Sundarban Dev Board | sundarbanaffairswb.in |

### PSUs (State-Owned Enterprises)
| ID | Organization | Domain |
|----|-------------|--------|
| `wbsedcl` | WBSEDCL | wbsedcl.in |
| `wbpdcl` | WBPDCL | wbpdcl.co.in |
| `wbsetcl` | WBSETCL | wbsetcl.in |
| `wbhidco` | WBHIDCO (New Town) | wbhidcoltd.com |
| `wbidc` | WBIDC | wbidc.com |
| `wbiidc` | WBIIDC | wbiidc.wb.gov.in |
| `kmda` | KMDA | kmda.wb.gov.in |
| `wbtc` | WBTC | wbtc.co.in |
| `cstc` | CTC (Calcutta Tramways) | calcuttatramways.com |
| `webel` | WEBEL | webel.in |
| `wbfc` | WBFC | wbfconline.org |
| `wbmdfc` | WBMDFC | wbmdfc.org |
| `wbtdcl` | WBTDCL (Tourism) | wbtdcl.wbtourismgov.in |
| `wbmsc_corp` | WBMSCL (Medical Services) | wbmsc.gov.in |
| `wbcadc` | WBCADC | wbcadc.com |
| `wbhb` | WB Housing Board | wbhousingboard.in |

### Government Universities (Non-Teaching Posts Only)
| ID | University | Domain |
|----|-----------|--------|
| `caluniv` | Calcutta University | caluniv.ac.in |
| `jaduniv` | Jadavpur University | jaduniv.edu.in |
| `makaut` | MAKAUT | makautwb.ac.in |
| `vidyasagar` | Vidyasagar University | vidyasagar.ac.in |
| `kalyani_univ` | University of Kalyani | klyuniv.ac.in |
| `ubkv` | UBKV Pundibari | ubkv.ac.in |
| `wbsu` | WB State University | wbsu.ac.in |
| `presiuniv` | Presidency University | presiuniv.ac.in |
| `iiests` | IIEST Shibpur | iiests.ac.in |
| `cnci` | CNCI Kolkata | cnci.ac.in |
| `aiimsk` | AIIMS Kalyani | aiimskalyani.edu.in |

> University scraper auto-skips teaching posts (professor, lecturer, faculty, reader, associate professor) — only non-teaching staff vacancies are captured.

---

## ⚙️ How It Works — Step by Step

### Step 1: Scraping
Each source is scraped on a configurable interval (boards every 6h, districts every 4h, rest every 24h). The scraper:
- Uses `httpx` for standard sites, `Playwright` for JS-rendered ones (WBPSC, WBSEDCL)
- Rotates User-Agent on each request from a pool of 5 real browser UA strings
- Adds 3–6 second random delay between requests to avoid rate-limiting
- Handles HTTP 429 (wait 30s), 503 (exponential backoff), 404 (log and skip)
- For `.nic.in` legacy domains: disables SSL verification

### Step 2: PDF Download & Text Extraction
For every notice with a PDF link:
1. Download bytes (skip if >8 MB, store URL only)
2. Try `pdfplumber` for digital PDFs
3. If extracted text <80 characters → fall back to OCR
4. OCR: `pdf2image` converts pages at 200 DPI → `pytesseract` with `ben+eng` language pack
5. If OCR output still <100 chars → retry at 300 DPI
6. Cache result in `pdf_cache` SQLite table (hash-keyed) — never OCR the same file twice

### Step 3: Bengali Numeral Translation
Before any parsing, Bengali digit characters (`০১২৩৪৫৬৭৮৯`) are mapped to ASCII (`0123456789`). This ensures dates and vacancy counts in Bengali-numeral PDFs parse correctly.

### Step 4: Field Extraction
From normalised text, these fields are extracted via regex patterns:
- `post_name` — name of the post
- `apply_end` — last application date (6 date formats supported)
- `pay_level` — pay band / pay level / grade pay
- `min_education` — lowest essential qualification level
- `age_limit_general` — UR upper age limit
- `notification_no` — advertisement/memo number
- `vacancies` — total vacancy count
- `apply_mode` — online / offline / walk-in / unknown
- `exam_date` — written examination date if mentioned

### Step 5: Multi-Post PDF Splitting
WBPSC Miscellaneous Services notifications often list 8–12 posts in a single PDF. The `multi_post.py` module detects this (by counting `Name of Post:` occurrences or table structure) and splits the PDF text into individual chunks — each yielding one DB row with one `post_name`.

### Step 6: Contractual Filter
**Before any DB insert**, `filters/contractual.py` checks the full text for hard-exclude keywords:

```
consolidated pay | purely contractual | on contract basis | fixed term
project based | ad-hoc basis | daily wage | work charge | muster roll
casual basis | honorarium | stipend | engagement of | purely temporary
```

If any match → `is_permanent = False` → record **never enters the database**.

Soft flags (`deputation`, `officiating`) are logged for manual review but do not auto-exclude.

### Step 7: Deduplication
Two-layer dedup system:
1. **Exact hash**: SHA256 of `source_url|notification_no|post_name` — checked on every insert
2. **Fuzzy match**: fuzzywuzzy ratio ≥88% within same source, last 30 days — detects updated/corrected notices. If matched: updates `apply_end`, `pdf_url`, increments `update_count`, resets `notified=0` so you get re-alerted.

### Step 8: Eligibility Scoring
Each job is scored against `config/filters.yaml` (your profile):

| Check | Points | Logic |
|-------|--------|-------|
| Age | 30 pts | Hard exclude if over limit (+ SC/ST +5, OBC +3 relaxation) |
| Education | 40 pts | Hard exclude if underqualified; overqualified is fine |
| Same district | 20 pts | Boost if job district matches your district |
| State-level post | 10 pts | Boost for posts available statewide |
| Layer match | 5 pts | Boost if layer is in your watched sectors |
| **Max score** | **105 pts** | Alert fires if score ≥ `min_match_score` (default: 60) |

### Step 9: Telegram Alert
Matched jobs trigger a formatted Telegram message:

```
━━━━━━━━━━━━━━━━━━━━━━━━
🔴 ✅ HIGH MATCH
━━━━━━━━━━━━━━━━━━━━━━━━
📋 POST    : Lower Division Clerk
🏛️ SOURCE  : North 24 Parganas DM Office
📍 LAYER   : DISTRICT | North 24 Parganas
💰 PAY     : Pay Level 2
🎓 EDU REQ : madhyamik
📮 APPLY   : OFFLINE
📅 DEADLINE: 2025-06-30 (6 days left)
🔗 PDF     : https://north24parganas.gov.in/...
━━━━━━━━━━━━━━━━━━━━━━━━
#WBGovtJob #district #North24Parganas
```

- 🔴 = ≤7 days left · ⚠️ = ≤14 days · 🔔 = >14 days
- 🔄 UPDATE tag added if a previously seen notification was modified
- 9 AM daily digest lists all jobs closing within 7 days in one message

---

## 🗂️ Project Structure

```
wb-govt-jobs-alert/
│
├── requirements.txt              # all pip dependencies
├── .env.example                  # secrets template
├── SETUP.md                      # step-by-step installation
├── README.md                     # this file
├── scheduler.py                  # APScheduler entry point (runs forever)
├── cli.py                        # Typer CLI (setup/run/jobs/deadlines/etc.)
│
├── config/
│   ├── sources.yaml              # all 68 source definitions (URL, scraper, interval)
│   ├── districts.yaml            # 23 district configs with domain/NIC flag
│   ├── keywords.yaml             # contractual signals, education hierarchy, post types
│   └── filters.yaml              # YOUR profile (age, education, district, category)
│
├── scrapers/
│   ├── base.py                   # BaseScraper: fetch/retry/rate-limit/SSL handling
│   ├── wbpsc.py                  # Playwright scraper for JS-rendered WBPSC site
│   ├── mscwb.py                  # httpx + BS4 for MSCWB
│   ├── wbprms.py                 # httpx + BS4 for WBPRMS panchayat board
│   ├── district.py               # Generic district scraper (4 fallback CSS selectors)
│   ├── department.py             # Generic department scraper (6 PDF link selectors)
│   ├── psu.py                    # PSU scraper (httpx or Playwright based on config)
│   └── university.py             # University scraper with teaching-post filter
│
├── parsers/
│   ├── pdf_text.py               # All field extraction functions (regex-based)
│   ├── pdf_ocr.py                # OCR pipeline: pdf2image → pytesseract → cache
│   ├── multi_post.py             # Split multi-post PDFs into individual job records
│   └── normalizer.py             # Pipeline coordinator: download → extract → build dict
│
├── filters/
│   ├── contractual.py            # Hard-exclude non-permanent posts
│   ├── eligibility.py            # Score job against user profile
│   └── dedup.py                  # SHA256 hash + fuzzy match deduplication
│
├── db/
│   ├── schema.sql                # SQLite table definitions + indexes
│   ├── store.py                  # All async DB operations (insert, update, query)
│   └── pdf_cache.py              # PDF OCR result cache (hash → text)
│
├── notifier/
│   ├── telegram.py               # Format + send Telegram alerts and digest
│   └── email_notifier.py         # SMTP TLS email fallback
│
├── features/
│   ├── change_detector.py        # Detect field changes in existing notices
│   ├── deadline_monitor.py       # 9 AM daily digest of urgent deadlines
│   └── exam_calendar.py          # Upcoming exam + deadline calendar view
│
└── tests/
    ├── test_contractual_filter.py # Contractual keyword detection tests
    ├── test_eligibility.py        # Age/education/district scoring tests
    ├── test_normalizer.py         # Date parsing, pay extraction, multi-post tests
    └── test_district_scraper.py   # District scraper selector fallback tests
```

---

## 🛠️ Tech Stack

| Package | Version | Purpose |
|---------|---------|---------|
| `httpx` | 0.27.0 | Async HTTP client for most scrapers |
| `playwright` | 1.44.0 | Headless browser for JS-rendered sites (WBPSC, WBSEDCL) |
| `beautifulsoup4` | 4.12.3 | HTML parsing |
| `lxml` | 5.2.2 | Fast BS4 backend |
| `pdfplumber` | 0.11.1 | Digital PDF text extraction |
| `pytesseract` | 0.3.10 | OCR engine wrapper |
| `Pillow` | 10.3.0 | Image handling for OCR pipeline |
| `pdf2image` | 1.17.0 | PDF → image conversion for OCR |
| `APScheduler` | 3.10.4 | Background job scheduling with jitter |
| `aiosqlite` | 0.20.0 | Async SQLite access |
| `PyYAML` | 6.0.1 | Config file parsing |
| `python-dotenv` | 1.0.1 | Load secrets from `.env` |
| `python-telegram-bot` | 21.3 | Send Telegram messages (async) |
| `rich` | 13.7.1 | Terminal tables, progress bars, colored output |
| `typer` | 0.12.3 | CLI framework |
| `python-dateutil` | 2.9.0 | Robust date parsing (fuzzy, dayfirst) |
| `fuzzywuzzy` | 0.18.0 | Fuzzy string matching for dedup |
| `python-Levenshtein` | 0.25.1 | C-accelerated backend for fuzzywuzzy |

**System dependencies:**
```bash
tesseract-ocr          # OCR engine
tesseract-ocr-ben      # Bengali language pack
poppler-utils          # PDF → image conversion (pdf2image backend)
chromium               # Playwright headless browser
```

---

## 🗄️ Database Schema

```sql
jobs           — one row per post, with all extracted fields + hash + notified flag
scrape_log     — one row per scrape run (source, timestamp, new/updated counts, errors)
job_changes    — audit log when a notice field changes (apply_end, pdf_url, vacancies)
alerts_sent    — record of every Telegram/email alert sent
pdf_cache      — extracted text keyed by PDF SHA256 hash (avoids re-OCR)
```

All tables created automatically on first run. SQLite in WAL journal mode for safe concurrent reads during scraping.

---

## 🚀 Quick Start

### 1. Install system packages
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv tesseract-ocr tesseract-ocr-ben poppler-utils
```

### 2. Python setup
```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

### 3. Configure secrets
```bash
cp .env.example .env
# Edit .env: add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
# Get bot token: message @BotFather → /newbot
# Get chat ID: message @userinfobot
```

### 4. First-time setup
```bash
python cli.py setup
# Prompts for age, category, education, district, block
# Creates wb_govt_jobs.db with all tables
```

### 5. Test one source
```bash
python cli.py run --source wbpsc
python cli.py jobs
```

### 6. Run everything
```bash
python cli.py run           # one-time full scan
python scheduler.py         # run continuously as background service
```

---

## 📟 CLI Reference

```bash
python cli.py setup                          # interactive first-run profile setup
python cli.py profile                        # show current profile
python cli.py profile --update               # update profile interactively

python cli.py run                            # scrape all active sources
python cli.py run --source wbpsc             # scrape one specific source

python cli.py jobs                           # list all permanent jobs (60-day window)
python cli.py jobs --match-only              # only jobs matching your profile
python cli.py jobs --layer district          # filter by layer (board/district/psu/etc.)
python cli.py jobs --district Howrah         # filter by district
python cli.py jobs --offline-only            # apply-by-post jobs ONLY (important!)
python cli.py jobs --days 30                 # adjust deadline window

python cli.py deadlines                      # all jobs sorted by apply_end
python cli.py deadlines --urgent             # only closing in ≤7 days

python cli.py calendar                       # exam + deadline calendar (8 weeks)
python cli.py calendar --weeks 4             # shorter window

python cli.py changes                        # recently modified notifications
python cli.py stats                          # scrape log: status per source

python cli.py digest                         # manually send Telegram deadline digest
python cli.py export --format csv            # export matched jobs to CSV
python cli.py export --format json --output myjobs.json
```

---

## 🔧 Configuration

### Your Profile (`config/filters.yaml`)
```yaml
profile:
  age: 28                      # your current age
  category: "UR"               # UR | SC | ST | OBC-A | OBC-B | EWS
  education: "graduation"      # key from education_hierarchy in keywords.yaml
  district: "Howrah"           # for district boost scoring
  block: ""                    # for GP/BDO level posts
  sectors:
    - board
    - district
    - psu
    - department
    - university
    - panchayat
  min_match_score: 60          # alert threshold (0–100)
  alert_channel: "telegram"    # telegram | email | both | none
```

### Adding/Disabling a Source (`config/sources.yaml`)
Set `active: false` on any source to disable it without deleting it.

### Scrape Intervals
- Boards (WBPSC, MSCWB, WBPRMS): every **6 hours**
- Districts: every **4 hours** (highest churn)
- Departments, PSUs, Universities: every **24 hours**
- All intervals have ±5 minute jitter to avoid thundering-herd

---

## 🧪 Running Tests

```bash
pip install pytest pytest-asyncio
pytest tests/ -v
```

Tests cover:
- All 13 hard-exclude contractual keywords
- Age relaxation for SC/ST/OBC categories
- Education level hierarchy comparisons
- 6 different date formats + Bengali numeral dates
- Pay level extraction variants
- Multi-post PDF detection and splitting
- District scraper CSS selector fallback chain
- NIC legacy SSL bypass behavior

---

## 🚨 Known Limitations

| Limitation | Detail |
|-----------|--------|
| Scanned image PDFs | OCR accuracy depends on scan quality; handwritten notices will fail |
| JS-heavy PSU sites | Some PSU portals load jobs via XHR/API calls that Playwright may miss |
| Session-gated portals | A few portals may require login — currently skipped |
| Bengali text extraction | pdfplumber handles most; complex Bengali layouts may need manual review |
| URL rot | Government portals frequently change paths without redirects — check `python cli.py stats` for 404 errors |

---

## 📂 Data Flow Summary

```
Official Portal
      │
      ├─ HTML page → scraper extracts notice list
      │
      └─ PDF link → download → pdfplumber
                                    │
                            text < 80 chars?
                                    │
                              YES → pytesseract OCR (ben+eng)
                              NO  → use digital text
                                    │
                            Bengali numerals → ASCII
                                    │
                            regex field extraction
                                    │
                            contractual filter
                                    │
                         is_permanent = False? → discard
                                    │
                         SHA256 hash dedup check
                                    │
                         fuzzy match dedup check → UPDATE existing
                                    │
                         eligibility score against profile
                                    │
                         score ≥ min_match_score?
                                    │
                               YES → Telegram alert
                               NO  → stored silently for CLI browsing
```

---

## 🤝 Contributing

This is a personal tool. If you fork it, change `config/filters.yaml` to your own profile. To add a new source, add an entry to `config/sources.yaml` and optionally `config/districts.yaml`.

Pull requests for bug fixes and new verified source URLs are welcome.

---

## 👤 Author

**Konko Maji**

Built with the assistance of **[Claude](https://claude.ai)** (Anthropic AI) for architecture design, code generation, URL verification (all 68+ government portal URLs were verified live before inclusion), and documentation.

> *"Every URL in this project was verified against the actual live government portal before being included. No guesswork, no dead links."*

---

## 📄 License

Personal use only. Not for commercial redistribution.

All scraped data originates from official Government of West Bengal websites and is used solely for personal job tracking purposes.

---

<div align="center">
<sub>Built for West Bengal · Runs on your own machine · Your data stays yours</sub>
</div>
