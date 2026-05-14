# WB Govt Jobs Alert — Setup Guide

## 1. System Packages

```bash
sudo apt update
sudo apt install python3.11 python3.11-venv tesseract-ocr tesseract-ocr-ben poppler-utils
```

## 2. Python Environment

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

## 3. Secrets Setup

```bash
cp .env.example .env
```

Edit `.env` with your values:
- **Telegram bot token**: Message `@BotFather` on Telegram → `/newbot`
- **Telegram chat ID**: Message `@userinfobot` on Telegram

## 4. First Run (Interactive Setup)

```bash
python cli.py setup
```

This prompts for: age, category, education, district, block, Telegram credentials, and creates `wb_govt_jobs.db` with all tables.

## 5. Test a Single Source

```bash
python cli.py run --source wbpsc
python cli.py jobs
```

## 6. Run Full Scan

```bash
python cli.py run
```

## 7. Run as Background Service (systemd)

```bash
sudo nano /etc/systemd/system/wb-govt-jobs-alert.service
```

Paste this content:

```ini
[Unit]
Description=WB Govt Jobs Alert
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/path/to/wb-govt-jobs-alert
ExecStart=/path/to/wb-govt-jobs-alert/venv/bin/python scheduler.py
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

Then enable:

```bash
sudo systemctl daemon-reload
sudo systemctl enable wb-govt-jobs-alert
sudo systemctl start wb-govt-jobs-alert
sudo systemctl status wb-govt-jobs-alert
```

## 8. Useful Commands

```bash
python cli.py stats               # all sources + last run status
python cli.py jobs --match-only   # jobs that match your profile
python cli.py deadlines --urgent  # closing in ≤7 days
python cli.py jobs --offline-only # apply-by-post jobs (often missed)
python cli.py calendar            # exam dates + deadlines calendar
python cli.py export --format csv --output my_jobs.csv
python cli.py digest              # manually send Telegram digest
```

## 9. Run Tests

```bash
pip install pytest pytest-asyncio
pytest tests/ -v
```

## Source Count

| Layer | Count |
|-------|-------|
| Boards / State | 3 |
| Districts | 23 |
| Departments | 15 |
| PSUs | 16 |
| Universities | 11 |
| **Total** | **68** |
