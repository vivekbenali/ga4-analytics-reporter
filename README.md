# GA4 Analytics Reporter

A command-line tool that connects to **Google Analytics 4** via the official Data API, pulls 90 days of traffic data, analyses it, and generates a **polished multi-page PDF report** — no third-party dashboards, no manual exports.

Built for marketers, agencies, and developers who want automated GA4 reporting for clients.

---

## What it produces

**Terminal output:**
- Traffic by channel (sessions, engagement rate, bounce rate)
- Top source / medium breakdown
- Top pages by views with bounce rates
- Device breakdown (mobile vs desktop vs tablet)
- Geographic breakdown with bot traffic signals
- New vs returning audience analysis
- Top events and conversion tracking
- 12-week session trend
- Top landing pages
- Analysis & prioritised recommendations

**PDF report (multi-page, colour-coded):**
- Cover page with objectives and table of contents
- KPI summary cards
- All data sections in formatted tables
- Critical issues with root cause and business impact
- Page-by-page recommendations
- Priority action plan with 60-day targets

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Create a Google Cloud Service Account

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. **APIs & Services → Library** → search **"Google Analytics Data API"** → Enable
3. **APIs & Services → Credentials → + Create Credentials → Service Account**
4. Name it anything → Create → go to the **Keys** tab → **Add Key → JSON** → download
5. Rename the file to `service_account.json` and place it in this folder

### 3. Grant access in Google Analytics

1. Go to [analytics.google.com](https://analytics.google.com) → **Admin → Property Access Management**
2. Click **+** → paste the service account email (from the JSON file, `client_email` field)
3. Set role to **Viewer** → Add

### 4. Find your GA4 Property ID

**Admin → Property Settings → Property ID** — it's a plain number like `123456789`  
*(Not the "G-XXXXXXXX" Measurement ID — that's different)*

---

## Usage

### Install the `ga4` CLI command (one-time setup)

```bash
sudo cp ga4 /usr/local/bin/ga4
```

Now you can run `ga4` from anywhere in the terminal.

### Commands

```bash
ga4 report        # Pull data and print terminal report
ga4 pdf           # Generate PDF from last saved data
ga4 run           # Pull data + generate PDF in one step
ga4 help          # Show help
```

### Examples

```bash
# Quickest way — set your property ID once
export GA4_PROPERTY_ID=123456789
ga4 run

# One-liner with all options
GA4_PROPERTY_ID=123456789 GA4_REPORT_NAME="Acme Corp" GA4_DAYS=30 ga4 run

# Just the terminal report, no PDF
GA4_PROPERTY_ID=123456789 ga4 report

# Just regenerate the PDF from existing data
GA4_REPORT_NAME="Acme Corp" ga4 pdf
```

### Without the CLI (direct Python)

```bash
GA4_PROPERTY_ID=123456789 python3 ga4_report.py
GA4_PROPERTY_ID=123456789 GA4_REPORT_NAME="Acme Corp" python3 generate_pdf_report.py
```

### All options

| Variable | Default | Description |
|---|---|---|
| `GA4_PROPERTY_ID` | *(required)* | Numeric GA4 property ID |
| `GA4_CREDENTIALS` | `service_account.json` | Path to service account JSON |
| `GA4_DAYS` | `90` | Days of data to pull (e.g. 30, 60, 90) |
| `GA4_REPORT_NAME` | `My Website` | Client/site name shown on the PDF cover |

### Example — last 30 days for a client

```bash
GA4_PROPERTY_ID=123456789 \
GA4_CREDENTIALS=./keys/client_key.json \
GA4_DAYS=30 \
GA4_REPORT_NAME="Client Name" \
python3 ga4_report.py && python3 generate_pdf_report.py
```

---

## File structure

```
ga4-analytics-reporter/
├── ga4_report.py           # Fetches GA4 data, prints terminal report, saves JSON
├── generate_pdf_report.py  # Reads JSON, generates PDF report
├── requirements.txt
├── README.md
└── .gitignore              # Excludes service_account.json and generated files
```

> **Never commit `service_account.json`** — it is already in `.gitignore`.  
> Add it to your password manager or use environment variables in CI.

---

## Requirements

- Python 3.8+
- A Google Cloud project with the **Google Analytics Data API** enabled
- A GA4 property with at least Viewer access granted to your service account

---

## Contributing

PRs welcome. Ideas for improvement:
- [ ] Add Claude AI analysis mode (via `ANTHROPIC_API_KEY`)
- [ ] Export to Google Slides
- [ ] Add comparison periods (vs previous 90 days)
- [ ] Add conversion funnel visualisation
- [ ] Add email delivery of the PDF report

---

## License

MIT
