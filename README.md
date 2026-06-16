# GTM AI Lead Scorer

Score B2B leads 0-100 using Claude API with composite firmographic, technographic, and behavioral signals. Replaces manual qualification.

## What it does

Takes a CSV of leads (or a single company) and outputs a score from 0-100 with:
- Tier classification: Hot / Warm / Cold
- Breakdown by signal type (size, industry, tech, behavioral)
- Top reason for the score
- Recommended next action

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Usage

**Score a CSV of leads:**

```bash
python scorer.py csv --input example_leads.csv --output scored_leads.csv
```

With ICP context for better accuracy:

```bash
python scorer.py csv \
  --input leads.csv \
  --output scored.csv \
  --icp "B2B SaaS companies, 50-500 employees, Series A-C, US/Canada, using HubSpot or Salesforce"
```

**Score a single company:**

```bash
python scorer.py single \
  --company "Acme Corp" \
  --website "acme.com" \
  --industry "SaaS" \
  --employees "150"
```

## Input CSV format

Required: `company` column. Optional columns improve scoring:

| Column | Description |
|--------|-------------|
| `company` | Company name |
| `website` | Company website |
| `industry` | Industry / vertical |
| `employees` | Headcount |
| `tech_stack` | Known tools (comma-separated) |
| `signals` | Behavioral signals (hiring, funding, intent) |

## Output

Sorted by score descending. Adds these columns:

| Column | Values |
|--------|--------|
| `score` | 0-100 |
| `tier` | Hot / Warm / Cold |
| `size_pts` | 0-25 |
| `industry_pts` | 0-25 |
| `tech_pts` | 0-25 |
| `behavioral_pts` | 0-25 |
| `top_reason` | One-sentence explanation |
| `recommended_action` | Next step |

## Cost

Uses `claude-haiku-4-5` — approximately $0.001 per lead. A 1,000-lead list costs ~$1.

## Requirements

- Python 3.9+
- `anthropic` SDK
- `ANTHROPIC_API_KEY` in environment
