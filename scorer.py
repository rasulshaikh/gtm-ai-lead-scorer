#!/usr/bin/env python3
"""
GTM AI Lead Scorer
Scores leads 0-100 using Claude API with composite firmographic +
technographic + behavioral signals.

Usage:
    python scorer.py --input leads.csv --output scored_leads.csv
    python scorer.py --company "Acme Corp" --website "acme.com" --industry "SaaS"
"""

import argparse
import csv
import json
import os
import sys
import time
from typing import Optional

import anthropic

SYSTEM_PROMPT = """You are a B2B lead scoring expert. Score leads from 0-100 based on ICP fit.

Scoring criteria:
- Company size fit (employees, ARR if known): 0-25 pts
- Industry/vertical fit: 0-25 pts
- Technographic signals (tech stack alignment): 0-25 pts
- Behavioral signals (intent, timing, triggers): 0-25 pts

Return ONLY valid JSON in this format:
{
  "score": <integer 0-100>,
  "tier": "<Hot|Warm|Cold>",
  "breakdown": {
    "company_size": <0-25>,
    "industry_fit": <0-25>,
    "technographic": <0-25>,
    "behavioral": <0-25>
  },
  "top_reason": "<one sentence why this score>",
  "recommended_action": "<Next step for sales/outreach>"
}"""


def score_lead(
    client: anthropic.Anthropic,
    company: str,
    website: Optional[str] = None,
    industry: Optional[str] = None,
    employees: Optional[str] = None,
    tech_stack: Optional[str] = None,
    signals: Optional[str] = None,
    icp: Optional[str] = None,
) -> dict:
    """Score a single lead using Claude."""
    lead_context = f"Company: {company}"
    if website:
        lead_context += f"\nWebsite: {website}"
    if industry:
        lead_context += f"\nIndustry: {industry}"
    if employees:
        lead_context += f"\nEmployees: {employees}"
    if tech_stack:
        lead_context += f"\nKnown tech stack: {tech_stack}"
    if signals:
        lead_context += f"\nBehavioral signals: {signals}"
    if icp:
        lead_context += f"\n\nTarget ICP: {icp}"

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{"role": "user", "content": lead_context}],
        system=SYSTEM_PROMPT,
    )

    raw = message.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def score_csv(
    input_path: str,
    output_path: str,
    icp: Optional[str] = None,
    delay: float = 0.5,
) -> None:
    """Score all leads in a CSV file."""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    with open(input_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    output_fields = fieldnames + ["score", "tier", "size_pts", "industry_pts",
                                   "tech_pts", "behavioral_pts", "top_reason",
                                   "recommended_action"]

    scored = []
    for i, row in enumerate(rows, 1):
        company = row.get("company") or row.get("Company") or row.get("name") or f"Lead {i}"
        print(f"[{i}/{len(rows)}] Scoring: {company}...", end=" ", flush=True)

        try:
            result = score_lead(
                client=client,
                company=company,
                website=row.get("website") or row.get("Website"),
                industry=row.get("industry") or row.get("Industry"),
                employees=row.get("employees") or row.get("Employees"),
                tech_stack=row.get("tech_stack") or row.get("Tech Stack"),
                signals=row.get("signals") or row.get("Signals"),
                icp=icp,
            )
            row["score"] = result["score"]
            row["tier"] = result["tier"]
            row["size_pts"] = result["breakdown"]["company_size"]
            row["industry_pts"] = result["breakdown"]["industry_fit"]
            row["tech_pts"] = result["breakdown"]["technographic"]
            row["behavioral_pts"] = result["breakdown"]["behavioral"]
            row["top_reason"] = result["top_reason"]
            row["recommended_action"] = result["recommended_action"]
            print(f"{result['score']}/100 ({result['tier']})")
        except Exception as e:
            print(f"ERROR: {e}")
            row["score"] = ""
            row["tier"] = "Error"
            row["top_reason"] = str(e)
            row["recommended_action"] = ""

        scored.append(row)
        if i < len(rows):
            time.sleep(delay)

    scored.sort(key=lambda r: int(r["score"] or 0), reverse=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=output_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(scored)

    hot = sum(1 for r in scored if r.get("tier") == "Hot")
    warm = sum(1 for r in scored if r.get("tier") == "Warm")
    print(f"\nDone. {len(scored)} leads scored → {output_path}")
    print(f"Hot: {hot}  Warm: {warm}  Cold: {len(scored) - hot - warm}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score B2B leads using Claude AI")
    sub = parser.add_subparsers(dest="cmd")

    csv_p = sub.add_parser("csv", help="Score a CSV file of leads")
    csv_p.add_argument("--input", required=True, help="Input CSV path")
    csv_p.add_argument("--output", default="scored_leads.csv", help="Output CSV path")
    csv_p.add_argument("--icp", help="Describe your ICP to improve scoring accuracy")
    csv_p.add_argument("--delay", type=float, default=0.5, help="Seconds between API calls")

    single_p = sub.add_parser("single", help="Score a single lead")
    single_p.add_argument("--company", required=True)
    single_p.add_argument("--website")
    single_p.add_argument("--industry")
    single_p.add_argument("--employees")
    single_p.add_argument("--tech-stack")
    single_p.add_argument("--signals")
    single_p.add_argument("--icp")

    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        sys.exit(1)

    if args.cmd == "csv":
        score_csv(args.input, args.output, icp=args.icp, delay=args.delay)
    elif args.cmd == "single":
        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        result = score_lead(
            client=client,
            company=args.company,
            website=args.website,
            industry=args.industry,
            employees=args.employees,
            tech_stack=args.tech_stack,
            signals=args.signals,
            icp=args.icp,
        )
        print(json.dumps(result, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
