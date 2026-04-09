# Contributing to WB 2026 Election Intelligence

Thank you for your interest in improving this project! 🙏

## Quick Start

1. **Fork** → 2. **Clone** → 3. **Branch** → 4. **Edit** → 5. **PR**

```bash
git clone https://github.com/YOUR_USERNAME/wb-election-2026-intelligence.git
cd wb-election-2026-intelligence
git checkout -b feature/my-improvement
# make changes
git commit -m "feat: description of change"
git push origin feature/my-improvement
# Open Pull Request on GitHub
```

## What We Need Most

### 🔢 Data Contributions
- Corrections to AC-level results (cite ECI source)
- Missing 2024 LS segment data for some ACs
- Verified candidate name corrections
- Updated adjudication data as final numbers come in

### 📊 New Data Sources
- AC-level caste composition (OBC/SC/ST breakdown)
- Historical election results pre-2021
- Booth-level data from ECI
- ASER/NSSO district-level updates

### 🕌 Demographic Model Improvements
- Sub-district or block-level Census data
- Migration-adjusted population estimates
- Better TFR source for WB districts post-2021

### 💻 Technical Contributions
- Mobile UX improvements
- Performance optimization (large JSON handling)
- Add charts/visualizations (Chart.js, D3)
- Bengali/Hindi language toggle

## Code Standards

- Vanilla JS only — no frameworks, no build tools needed
- All data must be cited in code comments with source URL
- Test by opening `index.html` directly in browser
- Mobile-first CSS approach

## Commit Message Format

```
feat: add new demographic model section
fix: correct Murshidabad AC data
data: update SIR figures post-final-roll
docs: add methodology notes
style: improve mobile table layout
```

## Contact

Open an issue or reach the author at: [github.com/konkomaji](https://github.com/konkomaji)

---

*All contributors are credited in the README. Political neutrality is required in all contributions.*
