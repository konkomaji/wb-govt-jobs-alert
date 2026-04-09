# 🗳️ WB 2026 Election Intelligence Dashboard

[![Live Demo](https://img.shields.io/badge/🔴_Live_Demo-GitHub_Pages-00c853?style=for-the-badge)](https://konkomaji.github.io/wb-election-2026-intelligence/)
[![Data Date](https://img.shields.io/badge/Data_As_Of-April_10,_2026-7c4dff?style=flat-square)](https://github.com/konkomaji/wb-election-2026-intelligence)
[![License](https://img.shields.io/badge/License-MIT-00bcd4?style=flat-square)](LICENSE)
[![Made by](https://img.shields.io/badge/Built_by-Konko_Maji-00c853?style=flat-square)](https://github.com/konkomaji)

> **West Bengal Assembly Election 2026** — Complete data intelligence dashboard. 294 Assembly Constituency predictions, SIR voter roll analysis, Adjudication data, Hindu-Muslim Demographic Intelligence Model, 2021 results + 2024 swing, candidate tracker. 100% client-side HTML. No backend needed.

---

## 🌐 Live Dashboard

**→ [konkomaji.github.io/wb-election-2026-intelligence](https://konkomaji.github.io/wb-election-2026-intelligence/)**

---

## ✨ What's Inside

| Section | Description |
|---|---|
| **◈ Overview** | Seat projection (Base + Demo model), key signals, phase schedule |
| **⬡ Seat Forecast** | All 294 AC predictions — Base Model + Demographic-Adjusted toggle |
| **🕌 Demographic Intel** | Muslim/Hindu zone classification, 2011→2026 projection, community vote-share |
| **≡ AC Database** | Full 294-AC searchable table with all electoral data |
| **⚠ SIR Analysis** | Special Intensive Revision voter roll data — deletions, risk-flagged ACs |
| **📋 Adjudication** | Eligible vs Not-Eligible voter determination, execution rate |
| **📍 Districts** | 23-district cards with demographic overlay |
| **👤 Candidates** | 2026 official candidate list — AITC, BJP, LF+, INC |
| **📘 Methodology** | Full source citations, model logic, disclaimer |

---

## 🕌 Demographic Intelligence Model — What & Why

A key feature unique to this dashboard is the **Hindu-Muslim Population Zone Classification** overlaid on electoral predictions.

### Methodology
1. **Base data**: [Census 2011](https://censusindia.gov.in/) — district-level religious composition (ORGI India)
2. **Projection to 2026**: 15-year compound growth using differential TFR:
   - Muslim TFR in WB ≈ **2.6–2.9** (SRS 2018–20, NFHS-5 2019–21)
   - Hindu TFR in WB ≈ **2.0–2.1** (same sources)
   - Muslim annual growth rate applied: ~1.6%/yr; Hindu: ~0.8%/yr
3. **Community vote-share basis**: CSDS-Lokniti post-poll 2021 WB Assembly survey
   - TMC receives ~77% of Muslim vote, ~45% of Hindu vote
   - BJP receives ~6% of Muslim vote, ~42% of Hindu vote
4. **Score adjustment**: Muslim Majority districts (+2 TMC), Plurality (+1 TMC), Hindu Dominant (<15%) (-1, mild BJP boost)

### Zone Classification
| Zone | Muslim% 2026 est. | Districts |
|---|---|---|
| 🟣 Muslim Majority | ≥50% | Murshidabad (68.9%), Malda (54.2%), Uttar Dinajpur (52.9%) |
| 🟣 Muslim Plurality | 35–50% | Birbhum (39.9%), South 24 Pgs (38.3%) |
| 🟡 Muslim Significant | 20–35% | Nadia, North 24 Pgs, Howrah, Kolkata, Hooghly, Dakshin Dinajpur, Coochbehar, Purba Bardhaman |
| 🟠 Hindu Dominant | <20% | Jalpaiguri, Bankura, Purulia, Paschim Bardhaman, Paschim Medinipur, Purba Medinipur, Alipurduar, Darjeeling, Jhargram, Kalimpong |

> **Disclaimer**: This is a statistical/academic model for political research purposes. It does not represent editorial views on any community. Actual outcomes depend on many factors not captured in this model.

---

## 📊 Seat Predictions (April 10, 2026)

| Model | TMC Total | BJP Total | Toss-Up |
|---|---|---|---|
| **Base Model** | **203** (184 Likely + 19 Lean) | **91** (73 Likely + 18 Lean) | 0 |
| **Demographic-Adjusted** | **203** (adjusted) | **85** | 6 |

*Majority mark: 148 of 294 seats*

---

## 📁 Data Sources

| # | Source | Details |
|---|---|---|
| S1 | **ECI 2021 WB Assembly Results** | All 294 ACs — Winner, Runner-Up, Votes, Margins, Turnout, Electors. April 2021 |
| S2 | **ECI 2024 Lok Sabha AC-wise Segment** | 42 PCs mapped to 294 ACs. LS June 2024 |
| S3 | **CEO WB — SIR Draft Electoral Roll 2026** | Post-SIR draft. Ref date: 01.01.2026. ~1.06 crore net deletion |
| S4 | **ECI/CEO WB — Adjudication Report** | Eligible vs Not-Eligible. April 2026. 1.19 crore total, 54.4% eligible |
| S5 | **ECI — 2026 WB Candidate List** | Official nominations. AITC, BJP, LF+, INC. April 2026 |
| S6 | **Census 2011 (ORGI)** | District-level religious composition — Muslim %, Hindu % |
| S7 | **CSDS-Lokniti Post-Poll Surveys** | 2021 WB Assembly + 2024 LS — community vote-share |
| S8 | **SRS Statistical Reports 2018–20** | TFR by religion and state |
| S9 | **NFHS-5 (2019–21)** | West Bengal fertility data by community |
| S10 | **ASER Reports 2022–24** | District socio-demographic baseline |
| S11 | **NSSO/PLFS 2022–23** | Economic and employment indicators by district |

---

## 🚀 GitHub Pages Setup (Step-by-Step)

### Quick Deploy (5 minutes)

```bash
# 1. Fork this repository
# Go to: https://github.com/konkomaji/wb-election-2026-intelligence
# Click "Fork" → Create fork

# 2. Clone your fork
git clone https://github.com/YOUR_USERNAME/wb-election-2026-intelligence.git
cd wb-election-2026-intelligence

# 3. (Optional) Update data in WB_2026_Master_Analysis.xlsx
# Then re-run: python3 scripts/build_html.py

# 4. Push to GitHub
git add .
git commit -m "Deploy WB 2026 Election Intelligence"
git push origin main

# 5. Enable GitHub Pages
# Go to: Settings → Pages → Source: Deploy from branch → Branch: main → / (root) → Save
# Your site will be live at: https://YOUR_USERNAME.github.io/wb-election-2026-intelligence/
```

### Repository Structure

```
wb-election-2026-intelligence/
├── index.html                    ← Main dashboard (self-contained)
├── WB_2026_Master_Analysis.xlsx  ← Source Excel data
├── README.md                     ← This file
├── LICENSE                       ← MIT License
└── scripts/
    └── build_html.py             ← (optional) rebuild HTML from Excel
```

### Updating Data

The `index.html` is **self-contained** — all data is embedded as JSON. To update:
1. Edit `WB_2026_Master_Analysis.xlsx`
2. Run `python3 scripts/build_html.py` to regenerate `index.html`
3. Commit and push

---

## 🤝 Contributing

Contributions are **warmly welcome**! This project thrives on community input.

### What We Need

- 🔢 **Data corrections** — If you spot errors in AC results, candidate names, or adjudication data
- 📊 **New data sources** — Caste composition data, booth-level analysis, NGO surveys
- 🕌 **Better demographic model** — Improved TFR sources, sub-district data, migration adjustments
- 🐛 **Bug fixes** — UI issues, mobile display, calculation errors
- 🌐 **Translations** — Bengali (বাংলা) and Hindi UI translations
- 🗺️ **New features** — Constituency map, historical trend charts, booth-level risk heatmap
- 📱 **Mobile improvements** — Touch-friendly interactions, PWA support

### How to Contribute

```bash
# 1. Fork the repo
# 2. Create a feature branch
git checkout -b feature/your-feature-name

# 3. Make your changes
# - Always cite data sources in code comments
# - Keep analysis politically neutral and data-driven

# 4. Test locally (just open index.html in browser)

# 5. Submit Pull Request
# - Describe what you changed and why
# - Link to data sources used
# - Include before/after screenshots for UI changes
```

### Contribution Guidelines

- **Data integrity first**: All data claims must link to verifiable public sources
- **Political neutrality**: Analysis must be data-driven; no editorial bias
- **Cite everything**: Census data, survey data, official reports — all must be cited
- **Code quality**: Keep JS vanilla (no frameworks), HTML semantic, CSS minimal

---

## 👤 About the Author

**Konko Maji** — [@konkomaji](https://github.com/konkomaji)

- 📊 **Social Media Ads Expert & Performance Marketer** — Scaling brands across Meta, Google, and programmatic platforms
- 🔬 **Ad Tech Explorer & Growth Hacker** — Deep interest in attribution, audience intelligence, and data-driven campaign strategy
- 🗳️ **Political Data Enthusiast & Independent Journalist** — Tracking Bengal politics through data, not narrative
- 📍 **West Bengal, India**

> *"Data is the antidote to noise. In election analysis, show the numbers — let people decide."*

---

## 📜 License

MIT License — Free to use, modify, and distribute with attribution.

```
Copyright (c) 2026 Konko Maji (github.com/konkomaji)
```

---

## 🔗 Related & Backlinks

- **Election Commission of India**: [eci.gov.in](https://eci.gov.in)
- **CEO West Bengal**: [ceo.wb.gov.in](https://ceo.wb.gov.in)
- **CSDS-Lokniti**: [lokniti.org](https://lokniti.org)
- **Census India**: [censusindia.gov.in](https://censusindia.gov.in)
- **NFHS Data**: [rchiips.org/nfhs](http://rchiips.org/nfhs)

---

<div align="center">

**Built with ❤️ for transparent political data analysis**

[🌐 Live Demo](https://konkomaji.github.io/wb-election-2026-intelligence/) · [📁 Repository](https://github.com/konkomaji/wb-election-2026-intelligence) · [👤 Author](https://github.com/konkomaji)

*West Bengal Election 2026 · 294 ACs · TMC vs BJP · SIR + Adjudication + Demographic Intelligence*

</div>
